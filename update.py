# %% import functions from other files
from src.libs import *
from src.utils import *
from src.process.process_tables import *
from src.process.align import *
from src.utility_scripts.transfer_data import *
from src.utility_scripts.create_meta_data import *
from src.process.compilation import *
from src.evaluate.finalize import finalize_yhat_data
import os
import logging
import shutil

user = getpass.getuser()
max_retries = 5

# Set pipeline parameters
data_folder = "data/LLM-data/data"
main_path = f"{data_folder}/methods_paper"

start_fold = 1
end_fold = 100

v_fold_100 = list(range(start_fold, end_fold + 1))

# %%
idx = "gemini_update"
model = retrieve_prompt(idx, main_path, prompt_col="Model")
model_class = retrieve_prompt(idx, main_path, prompt_col="Model-Class")
claude_model = "claude-sonnet-4-6"


# Move data to folder and create meta table
move_data = False
if move_data:
    move_data_from_full_to_methods_update(data_folder)
    create_meta_table_update(
        data_folder, cols_to_keep, filename_meta_table="meta_table_update.csv"
    )

# %% Main code
df_meta = pd.read_csv(f"{main_path}/meta/meta_table_update.csv")
df_to_process = df_meta.loc[df_meta["id_fold_100"].isin(v_fold_100)].reset_index(
    drop=True
)
yhat_folder = f"{main_path}/yhat/{idx}"
os.makedirs(yhat_folder, exist_ok=True)

log_filename = f"{yhat_folder}/_log_{idx}.txt"
logging.basicConfig(
    filename=log_filename,
    level=logging.ERROR,
    format="%(asctime)s:%(levelname)s:%(message)s",
)

tables_to_process = (
    df_to_process[
        [
            "id_state_table",
            "state",
            "table_name",
            "num_parts",
            "table_sort",
            "id_fold_100",
        ]
    ]
    .drop_duplicates(subset=["id_state_table", "state", "table_name"])
    .reset_index(drop=True)
)

# %%
for i in range(tables_to_process.shape[0]):
    table_id = tables_to_process["id_state_table"][i]

    state_folder = tables_to_process["state"][i]
    table_name = tables_to_process["table_name"][i]

    if state_folder == "CA":
        continue

    sub_df_to_process = df_to_process[
        (df_to_process["state"] == state_folder)
        & (df_to_process["table_name"] == table_name)
    ].reset_index(drop=True)

    output_folder = Path(f"{yhat_folder}/{state_folder}/{table_name}")

    print("\n\nRunning:")
    print(f"[{i}/{len(tables_to_process)}]:", output_folder)
    print("-" * 20)
    # print("\n\n")

    # 1. Preprocess
    preprocess_image(sub_df_to_process, main_path, output_folder)

    # 2. Process with LLM
    retries = 0
    while retries < max_retries:
        try:
            process_image_with_llm(
                idx,
                sub_df_to_process,
                main_path,
                output_folder,
                state_folder,
                table_name,
                model,
                model_class=model_class,
            )
            break
        except DeadlineExceeded as e:
            retries += 1
            print(
                f"Attempt {retries} failed with DeadlineExceeded error. Retrying in 5 seconds..."
            )
            time.sleep(5)
        except Exception as e:
            # For any other exceptions, you might want to handle them differently
            print(f"An unexpected error occurred when processing: {e}")
            break

    # # 3. Align
    try:
        align_yhat(
            main_path,
            idx,
            output_folder,
            state_folder,
            table_name,
            claude_model,
            sub_df_to_process,
            align_with_y=False,
        )
    except Exception as e:
        print(f"An unexpected error occurred when aligning: {e}")
        logging.error(f"Error aligning {state_folder}/{table_name}: {e}")


# %% Compile
output_folder = f"{yhat_folder}/_aggregated_outputs"
os.makedirs(output_folder, exist_ok=True)

# Aggregate output
compiled_df = compile_output(
    tables_to_process,
    main_path,
    yhat_folder,
    output_folder,
    output_file_name=f"compiled_yhat_fold{start_fold}-{end_fold}.csv",
)

# %% Identify recitation errors
recitation_tables = []
for i in range(tables_to_process.shape[0]):
    table_id = tables_to_process["id_state_table"][i]
    state_folder = tables_to_process["state"][i]
    table_name = tables_to_process["table_name"][i]

    if state_folder == "CA":
        continue

    table_file = Path(
        f"{yhat_folder}/{state_folder}/{table_name}/yhat_{table_name}_Table1.csv"
    )
    if not table_file.exists():
        print(f"yhat output file for {state_folder}/{table_name} does not exist.")
    else:
        continue

    response = Path(
        f"{yhat_folder}/{state_folder}/{table_name}/response_{table_name}.json"
    )
    if not response.exists():
        continue
    response_dict = json.load(open(response))
    reason = response_dict["candidates"][0]["finish_reason"]
    if reason == "RECITATION":
        print(f"--> Recitation error detected for {state_folder}/{table_name}")
        # recitation_tables.append(table_id)

# %%
compiled_df['end_date'] = pd.to_datetime(compiled_df['end_date'])
compiled_df['year'] = compiled_df['end_date'].dt.year
compiled_df.year.hist() 
# %%
