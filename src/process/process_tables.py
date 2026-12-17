# %%
from src.utils import *


class Table(BaseModel):
    title: str = Field(description="Title of the table.")
    column_names: List[str] = Field(description="List of column names in the table.")
    row_names: List[str] = Field(description="List of row names in the table.")
    data: List[List[str]] = Field(description="2D list representing the table data.")
    footnotes: Optional[str] = Field(
        default=None, description="Any footnotes associated with the table."
    )


class TableCSV(BaseModel):
    title: str = Field(description="Title of the table.")
    table: str = Field(description="CSV string representing the table data.")
    footnotes: Optional[str] = Field(
        default=None, description="Any footnotes associated with the table."
    )


class TableResponse(BaseModel):
    table_list: List[Table] = Field(
        description="List of tables extracted from the image."
    )


class TableCSVResponse(BaseModel):
    table_list: List[TableCSV] = Field(
        description="List of tables extracted from the image."
    )


def table_to_csv(table_string, delimiter="|"):
    lines = table_string.strip().split("\n")

    # Find the header line and separator line
    header_line = None
    separator_line = None
    data_lines = []

    for i, line in enumerate(lines):
        if (
            line.strip().startswith(delimiter)
            and i + 1 < len(lines)
            and "---" in lines[i + 1]
        ):
            header_line = line
            separator_line = lines[i + 1]
            data_lines = lines[i + 2 :]
            break

    if header_line is None:
        raise ValueError("Table header not found")

    # Parse the header cells
    header_cells = [
        cell.strip() for cell in header_line.strip(delimiter).split(delimiter)
    ]

    # Now parse the data lines
    data_rows = []
    for line in data_lines:
        if not line.strip().startswith("|"):
            continue  # skip any non-table lines
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) != len(header_cells):
            continue  # Skip lines that don't match header length
        data_rows.append(cells)

    # Now write to CSV
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(header_cells)
    writer.writerows(data_rows)
    csv_string = output.getvalue()
    output.close()
    return csv_string


def run_claude(model="", prompt="", original_image="", max_tokens=4000):

    dotenv.load_dotenv()
    client = anthropic.Anthropic()

    message = client.messages.create(
        model=model,
        max_tokens=max_tokens,
        temperature=0,
        system=prompt,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": "image/jpeg",
                            "data": f"{original_image}",
                        },
                    }
                ],
            }
        ],
    )

    return message


def run_gemini(
    model="gemini-1.5-pro", prompt="", image_files=[], pdmodel=TableResponse
):

    client = genai.Client()

    images = []
    for image_file in image_files:
        uploaded = client.files.upload(file=image_file)
        images.append(uploaded)

    response = client.models.generate_content(
        model=model,
        contents=images + [prompt],
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=pdmodel,  # use the Pydantic model directly
        ),
    )

    return response


def run_gpt(model="gpt-4o", prompt="", image="", max_tokens=4000):
    api_key = os.environ["CHATGPT_API_KEY"]
    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"}

    payload = {
        "model": model,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/jpeg;base64,{image}"},
                    },
                ],
            }
        ],
        "max_tokens": max_tokens,
    }

    response = requests.post(
        "https://api.openai.com/v1/chat/completions", headers=headers, json=payload
    )
    print(response.json())

    return response.json()["choices"][0]["message"]["content"]


def run_llama(model="llama3.2-90b-vision", prompt="", image="", max_tokens=4000):
    # Initialize the SDK
    llama = LlamaAPI(os.environ["LLAMA_API_KEY"])

    prompt += "MAKE SURE THAT THE TABLE IS DELIMITED USING COMMAS."

    # Build the API request
    api_request_json = {
        "model": model,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/jpeg;base64,{image}"},
                    },
                ],
            }
        ],
        "max_tokens": max_tokens,
    }

    # Execute the Request
    response = llama.run(api_request_json)
    csv_string = response.json()["choices"][0]["message"]["content"]
    print(csv_string)

    # Remove title row
    # Split the CSV string into individual lines
    lines = csv_string.splitlines()

    if lines:
        # Read the first line using csv.reader to handle CSV parsing correctly
        first_line = lines[0]
        f = StringIO(first_line)
        reader = csv.reader(f)
        first_row = next(reader)

        # Check if the first row has only one cell
        if len(first_row) == 1:
            # Remove the first line
            lines = lines[1:]
            # Reconstruct the CSV string without the first line
            csv_string = "\n".join(lines)
    return csv_string


def get_middle_of_image(
    cropped_img, side_width=300, side_height=300, vadjust=0, hadjust=0
):
    # Get the dimensions of the cropped image
    width, height = cropped_img.size

    # Calculate the coordinates of the middle bit
    left = (width - side_width) / 2 + hadjust
    top = (height - side_height) / 2 + vadjust
    right = (width + side_width) / 2 + hadjust
    bottom = (height + side_height) / 2 + vadjust

    # Crop the middle bit
    image_middle = cropped_img.crop((left, top, right, bottom))

    return image_middle


def determine_rotation(image, rotations=[-90, 90], side_width=300, side_height=300):
    """
    Determine the best rotation for the image based on text detection.

    :param image: PIL Image object
    :return: Tuple (best_rotation, rotated_image)
    """
    # rotations = [-90, 90]
    max_text_length = 0
    best_rotation = 0
    first_second_ratio = None
    best_image = image
    for rotation in rotations:
        rotated_img = image.rotate(rotation, expand=True)
        middle_img = get_middle_of_image(rotated_img, side_width, side_height)
        # middle_img.show()
        data = get_pytesseract_output(middle_img)
        # nums = [n for n in data['text'] if n.strip() != '']
        # text_length = len(nums)
        text_length = len("".join(data["text"]).strip())
        # print(f"Rotation {rotation}: detected text length = {text_length}")

        if text_length > max_text_length:
            first_second_ratio = text_length / (max_text_length + 1)
            max_text_length = text_length
            best_rotation = rotation
            best_image = rotated_img

    # print(f"Best rotation determined: {best_rotation} degrees")
    return best_rotation, first_second_ratio, best_image


def query(filename):
    dotenv.load_dotenv()

    API_URL = "https://api-inference.huggingface.co/models/microsoft/table-transformer-detection"
    headers = {"Authorization": f"Bearer {os.environ['HF_API_TOKEN']}"}

    for _ in range(2):
        with open(filename, "rb") as f:
            data = f.read()
        response = requests.post(API_URL, headers=headers, data=data)
        json_response = response.json()

        if "error" in json_response:
            print(
                f"Response: {json_response['error']}. Waiting for {json_response['estimated_time']} seconds."
            )
            time.sleep(json_response["estimated_time"])
        else:
            return json_response

    print("Failed to get a successful response after 2 attempts.")
    return None


def get_pytesseract_output(
    img, config=r"--oem 3 --psm 6 -c tessedit_char_whitelist=0123456789"
):
    # Use pytesseract to extract characters and their confidence scores
    data = pytesseract.image_to_data(
        img, output_type=pytesseract.Output.DICT, config=config
    )
    # print(data)
    # Extract words and their confidence scores
    words = [w for w in data["text"] if w.strip() != ""]
    confidences = [
        int(c) for c, w in zip(data["conf"], data["text"]) if w.strip() != ""
    ]
    # print(words)
    # print(confidences)
    # Calculate median and mean of the confidence scores
    median_confidence = np.median(confidences)
    mean_confidence = np.mean(confidences)
    # print(median_confidence, mean_confidence)
    return data


def run_table_transformer(image):
    image_processor = AutoImageProcessor.from_pretrained(
        "microsoft/table-transformer-detection"
    )
    model = TableTransformerForObjectDetection.from_pretrained(
        "microsoft/table-transformer-detection"
    )

    inputs = image_processor(images=image, return_tensors="pt")
    outputs = model(**inputs)

    # convert outputs (bounding boxes and class logits) to Pascal VOC format (xmin, ymin, xmax, ymax)
    target_sizes = torch.tensor([image.size[::-1]])
    # Setting threshold low because we always expect a table on our images
    image_processor.post_process_object_detection(outputs)
    results = image_processor.post_process_object_detection(
        outputs, threshold=0.01, target_sizes=target_sizes
    )[0]
    return results, model


def get_tatr_label(image):
    results, model = run_table_transformer(image)

    # Find the index of the largest score
    max_score_index = np.argmax(results["scores"].detach().numpy())

    # Get table tranformer image label
    label = results["labels"][max_score_index]
    label = model.config.id2label[label.item()]
    return label


def rotate_image(image):

    # Get implied rotation from pytesseract
    rotation, ratio, _ = determine_rotation(
        image, rotations=[0, -90, 90], side_width=500, side_height=500
    )
    # print(f"Implied rotation by pytesseract: {rotation}")

    # If the rotation isn't clear, double check using table transformer
    if ratio != None and ratio <= 1.5:
        label = get_tatr_label(image)
        if label != "table rotated":
            rotation = 0

            print("TATR overrides --> table is not rotated.")

    return image.rotate(rotation, expand=True), rotation


def crop_image(image, block):
    # Get the bounding box of the table
    bbox = block["Geometry"]["BoundingBox"]

    # Convert bounding box coordinates to image coordinates
    width, height = image.size
    left = width * bbox["Left"]
    top = height * bbox["Top"]
    right = left + (width * bbox["Width"])
    bottom = top + (height * bbox["Height"])

    # Crop
    crop_area = [left, top, right, bottom]
    return image.crop(crop_area), crop_area


def rotate_crop_area(image_size, crop_area, angle):
    width, height = image_size
    left, top, right, bottom = crop_area

    if angle == 0:
        return crop_area
    elif angle == 90:
        new_left = top
        new_top = width - right
        new_right = bottom
        new_bottom = width - left
    elif angle == -90:
        new_left = height - bottom
        new_top = left
        new_right = height - top
        new_bottom = right
    else:
        raise ValueError("Angle must be 0, 90, or -90 degrees")

    return [new_left, new_top, new_right, new_bottom]


def preprocess_image(df, main_path, output_folder):

    for i, row in df.iterrows():
        state_folder = row["state"]
        filename = row["table_part_name"]
        table_sort = row["table_sort"]

        filepath_jpg = f"{main_path}/jpg/{state_folder}/{table_sort}/{filename}.jpg"
        filepath_json = f"{main_path}/json/{state_folder}/{table_sort}/{filename}.json"

        # Create the output directory if it doesn't exist
        os.makedirs(output_folder, exist_ok=True)
        # If already processed, skip
        filepath_processed = f"{output_folder}/img_processed_{filename}.jpg"
        if os.path.exists(filepath_processed):
            # print(f"File {state_folder}/{filename} already processed.")
            return

        image = Image.open(filepath_jpg).convert("RGB")

        try:
            with open(filepath_json, "r") as file:
                json_data = json.load(file)

            if not json_data:
                image.save(filepath_processed)
                print("XXX No JSON data.")
                return

            # Rotate
            overall_rotation = 0
            max_confidence = 0

            blocks_map = get_blocks_map(json_data["Blocks"])
            for block in json_data["Blocks"]:

                if block["BlockType"] == "TABLE":

                    # Crop and rotate
                    cropped_img, crop_area = crop_image(image, block)
                    rotated_img, rotation = rotate_image(cropped_img)

                    # Store info
                    confidence = block["Confidence"]
                    if confidence >= max_confidence:
                        overall_rotation = rotation
                        max_confidence = confidence
        except:
            print("XXX Error processing JSON. Skipping rotation.")
            overall_rotation = 0

        # Rotate image
        rotated_img = image.rotate(overall_rotation, expand=True)
        rotated_img.save(filepath_processed)


def get_prompt_elements(
    idx, path, output_folder, state_folder, file_name, table_num, table_sort
):
    # Load table title
    table_title_path = f"{output_folder}/title_{file_name}_Table{table_num}.txt"
    table_title = open(table_title_path, "r").read()

    # Col header instructions
    col_header_instructions = retrieve_prompt(
        idx, path, prompt_col=f"{prompt_dict[table_sort]} Column Header Instructions"
    )

    # Load county names
    county_names = load_county_names(path, state=state_folder)

    return table_title, col_header_instructions, county_names


def get_state_instructions(main_path, state_folder):
    prompt_file = f"{main_path}/meta/state_instructions.csv"
    prompts = pd.read_csv(prompt_file)

    if state_folder in prompts.state.unique():
        prompt = prompts[prompts["state"] == state_folder][
            "additional_instructions"
        ].item()
    else:
        prompt = ""

    return prompt


def extract_tables(
    idx,
    df,
    main_path,
    output_folder,
    state_folder,
    table_name,
    model,
    model_class="claude",
    structured_response=True,
):
    # print(f"Running with {model_class}")

    # Load table JPGs
    page_jpgs = get_filenames(
        output_folder, filetype="jpg", prefix=f"img_processed_{table_name}"
    )

    # If there's no valid pages, break
    if len(page_jpgs) == 0:
        print("No JPGs found.")
        return

    table_sort = df["table_sort"].unique()
    if len(table_sort) > 1:
        raise ValueError("Multiple table sorts found in the dataframe.")
    table_sort = table_sort[0]

    # Load prompt
    main_prompt = retrieve_prompt(idx, main_path, prompt_col=f"Main Prompt")
    sort_prompt = retrieve_prompt(
        idx, main_path, prompt_col=f"{prompt_dict[table_sort]} Prompt"
    )
    state_instructions = get_state_instructions(main_path, state_folder)

    if len(page_jpgs) == 1:
        page_count = "a page"
    elif len(page_jpgs) > 1:
        page_count = f"a set of {len(page_jpgs)} pages"

    # Combine prompts
    prompt = main_prompt.format(
        state=state_folder,
        format_instructions=sort_prompt,
        page_count=page_count,
        additional_instructions=state_instructions,
    )

    # print(prompt)
    save_run_info(
        output_folder,
        f"LLM_prompt_{table_name}",
        prompt,
    )

    # Process table with claude
    encoded_images = [encode_image(page_jpg) for page_jpg in page_jpgs]

    if model_class == "claude":
        # TODO: implement
        raise NotImplementedError("Claude processing not implemented yet.")

    elif model_class == "gemini":
        if structured_response:
            response = run_gemini(
                model=model, prompt=prompt, image_files=page_jpgs, pdmodel=TableResponse
            )

            # Save full response
            response_dict = response.to_json_dict()
            with open(f"{output_folder}/response_{table_name}.json", "w") as f:
                json.dump(response_dict, f, indent=4)

            TR = TableResponse.model_validate_json(response.text)

        else:
            response = run_gemini(
                model=model,
                prompt=prompt,
                image_files=page_jpgs,
                pdmodel=TableCSVResponse,
            )

            # Save full response
            response_dict = response.to_json_dict()
            with open(f"{output_folder}/response_{table_name}.json", "w") as f:
                json.dump(response_dict, f, indent=4)

            TR = TableCSVResponse.model_validate_json(response.text)

    elif model_class == "chatgpt":
        raise NotImplementedError("ChatGPT processing not implemented yet.")

    elif model_class == "llama":
        raise NotImplementedError("LLaMA processing not implemented yet.")

    return TR


def convert_response_to_csv(
    response, output_folder, table_name, structured_response=True
):
    for table_idx, table in enumerate(response.table_list):
        filepath = f"{output_folder}/yhat_{table_name}_Table{table_idx+1}.csv"

        if structured_response:
            # Basic checks
            if len(table.column_names) < 1:
                raise ValueError(
                    "column_names must include at least the row-label column."
                )

            if len(table.data) != len(table.row_names):
                raise ValueError(
                    f"Expected len(data) == len(row_names), got {len(table.data)} and {len(table.row_names)}."
                )

            expected_data_cols = len(table.column_names) - 1

            with open(filepath, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)

                # Header row
                writer.writerow(table.column_names)

                # Data rows
                for row_name, row_values in zip(table.row_names, table.data):
                    if len(row_values) != expected_data_cols:
                        print(f"Skipping row {row_name} with {len(row_values)} values.")
                        continue
                    writer.writerow([row_name] + row_values)

        else:
            csv_string = table.table
            with open(filepath, "w", newline="", encoding="utf-8") as f:
                f.write(csv_string)

        # Save table title and footnotes
        with open(
            f"{output_folder}/title_{table_name}_Table{table_idx+1}.txt", "w"
        ) as f:
            f.write(table.title)

        if table.footnotes:
            with open(
                f"{output_folder}/footnotes_{table_name}_Table{table_idx+1}.txt", "w"
            ) as f:
                f.write(table.footnotes)


def process_image_with_llm(
    idx,
    sub_df_to_process,
    main_path,
    output_folder,
    state_folder,
    table_name,
    model,
    model_class="gemini",
    structured_response=True,
):
    dotenv.load_dotenv()
    start_time = time.time()

    # Check if the output file already exists
    filepath_out_yhat = f"{output_folder}/yhat_{table_name}_Table1.csv"
    if os.path.exists(filepath_out_yhat):
        print(
            f"-->Output file for {state_folder}/{table_name} already exists. Skipping."
        )
        return

    if os.path.exists(f"{output_folder}/response_chat_{table_name}.json"):
        response = json.load(open(f"{output_folder}/response_chat_{table_name}.json"))
        TR = TableResponse(**response)

    else:
        filepath_out_json = f"{output_folder}/response_{table_name}.json"
        if os.path.exists(filepath_out_json):
            print(
                f"-->Response file for {state_folder}/{table_name} already exists. Skipping."
            )
            return

        print(f"-->Processing {state_folder}: {table_name}\n\n")
        # Run LLM to OCR the table
        TR = extract_tables(
            idx,
            sub_df_to_process,
            main_path,
            output_folder,
            state_folder,
            table_name,
            model,
            model_class=model_class,
            structured_response=structured_response,
        )
    convert_response_to_csv(
        TR, output_folder, table_name, structured_response=structured_response
    )
    end_time = time.time()
    execution_time = end_time - start_time
    print(f"Execution time: {execution_time} seconds")
    time.sleep(1)

    # %%
