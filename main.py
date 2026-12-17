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

idx = "gemini6"
model = retrieve_prompt(idx, main_path, prompt_col="Model")
model_class = retrieve_prompt(idx, main_path, prompt_col="Model-Class")
# claude_model = retrieve_prompt("gemini4", main_path, prompt_col="Model")
claude_model = "claude-sonnet-4-6"

if idx == "ablation1":
    structured_response = False
else:
    structured_response = True


# Move data to folder and create meta table
move_data = False
if move_data:
    move_data_from_full_to_methods(data_folder)
    create_meta_table(data_folder, cols_to_keep)

# Main code
df_meta = pd.read_csv(f"{main_path}/meta/meta_table.csv")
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

# Identify unique tables (which may contain multiple parts)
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
# for i in range(tables_to_process.shape[0]):
#     table_id = tables_to_process["id_state_table"][i]

#     state_folder = tables_to_process["state"][i]
#     table_name = tables_to_process["table_name"][i]

#     if state_folder != "NY":
#         continue

#     # if table_name != "1955-1956_Counties":
#     #     continue

#     sub_df_to_process = df_to_process[
#         (df_to_process["state"] == state_folder)
#         & (df_to_process["table_name"] == table_name)
#     ].reset_index(drop=True)

#     output_folder = Path(f"{yhat_folder}/{state_folder}/{table_name}")

#     filepath_out_json = f"{output_folder}/response_{table_name}.json"
#     # if os.path.exists(filepath_out_json):
#     #     continue

#     print("\n\nRunning:")
#     print(f"[{i}/{len(tables_to_process)}]:", output_folder)
#     print("-" * 20)
#     # print("\n\n")

#     # 1. Preprocess
#     preprocess_image(sub_df_to_process, main_path, output_folder)

#     # 2. Process with LLM
#     retries = 0
#     while retries < max_retries:
#         try:
#             process_image_with_llm(
#                 idx,
#                 sub_df_to_process,
#                 main_path,
#                 output_folder,
#                 state_folder,
#                 table_name,
#                 model,
#                 model_class=model_class,
#                 structured_response=structured_response,
#             )
#             break
#         except DeadlineExceeded as e:
#             retries += 1
#             print(
#                 f"Attempt {retries} failed with DeadlineExceeded error. Retrying in 5 seconds..."
#             )
#             time.sleep(5)
#         except Exception as e:
#             # For any other exceptions, you might want to handle them differently
#             print(f"An unexpected error occurred when processing: {e}")
#             break

#     # # 3. Align
#     try:
#         align_yhat(
#             main_path,
#             idx,
#             output_folder,
#             state_folder,
#             table_name,
#             claude_model,
#             sub_df_to_process,
#             align_with_y=True,
#         )
#     except Exception as e:
#         print(f"An unexpected error occurred when aligning: {e}")
#         logging.error(f"Error aligning {state_folder}/{table_name}: {e}")

# %%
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

# %%
compile_y_tables(
    df_to_process,
    yhat_folder,
    main_path,
    output_folder,
    f"compiled_y_fold{start_fold}-{end_fold}.csv",
    cols_to_keep,
)

# %% Identify recitation errors
recitation_tables = []
for i in range(tables_to_process.shape[0]):
    table_id = tables_to_process["id_state_table"][i]
    state_folder = tables_to_process["state"][i]
    table_name = tables_to_process["table_name"][i]
    table_path = Path(
        f"{yhat_folder}/{state_folder}/{table_name}/yhat_{table_name}_Table1.csv"
    )
    if table_path.exists():
        continue

    response = Path(
        f"{yhat_folder}/{state_folder}/{table_name}/response_{table_name}.json"
    )
    if not response.exists():
        continue
    response_dict = json.load(open(response))
    reason = response_dict["candidates"][0]["finish_reason"]
    if reason == "RECITATION":
        recitation_tables.append(table_id)


# %%
df = finalize_yhat_data(data_folder, idx=idx, start_fold=start_fold, end_fold=end_fold)

# %%
df["recitation_error"] = df["id_state_table"].isin(recitation_tables)
# df[df.recitation_error == False]._merge.value_counts()

print(f"Share with recitation error: {len(df[df.recitation_error == True])/len(df)}")
df_recitation = df[df.recitation_error == True].copy()
df = df[df.recitation_error == False].reset_index(drop=True)

# %% Exclude trailers, trucks and motorcycles
df = df[~df["field_y"].isin(["Trailers", "Trucks", "Motorcycles"])].copy()
df = df[~df["field_yhat"].isin(["Trailers", "Trucks", "Motorcycles"])].copy()

df.to_csv(
    f"{output_folder}/compare_y_yhat_fold{start_fold}-{end_fold}.csv", index=False
)

# %% Get Textract performance for comparison
