#!/usr/bin/env bash
# Copyright FunASR (https://github.com/alibaba-damo-academy/FunASR). All Rights Reserved.
#  MIT License  (https://opensource.org/licenses/MIT)

workspace="$PWD"

# Set these in the environment to use a different device list or dataset.
export CUDA_VISIBLE_DEVICES="${CUDA_VISIBLE_DEVICES-0,1}"
train_data="${TRAIN_DATA-$workspace/data/train.jsonl}"
val_data="${VAL_DATA-$workspace/data/val.jsonl}"

# torchrun needs one worker per visible device. Preserve scheduler-provided UUIDs.
device_id='(0|[1-9][0-9]*|GPU-[[:xdigit:]][[:xdigit:]-]*|MIG-(GPU-)?[[:xdigit:]][[:xdigit:]-]*(/[0-9]+/[0-9]+)?)'
if [[ ! "$CUDA_VISIBLE_DEVICES" =~ ^$device_id(,$device_id)*$ ]]; then
    echo "Set CUDA_VISIBLE_DEVICES to a comma-separated list of GPU IDs (for example 0 or 0,1)." >&2
    exit 1
fi
IFS=, read -ra devices <<< "$CUDA_VISIBLE_DEVICES"
seen=","
for device in "${devices[@]}"; do
    if [[ "$seen" == *",$device,"* ]]; then
        echo "Duplicate GPU in CUDA_VISIBLE_DEVICES: $device" >&2
        exit 1
    fi
    seen+="$device,"
done
gpu_num=${#devices[@]}

# model_name from model_hub, or model_dir in local path

## option 1, download model automatically
model_name_or_model_dir="iic/SenseVoiceSmall"

## option 2, download model by git
#local_path_root=${workspace}/modelscope_models
#mkdir -p ${local_path_root}/${model_name_or_model_dir}
#git clone https://www.modelscope.cn/${model_name_or_model_dir}.git ${local_path_root}/${model_name_or_model_dir}
#model_name_or_model_dir=${local_path_root}/${model_name_or_model_dir}


# The *_example.jsonl files only illustrate the format.
for manifest in "$train_data" "$val_data"; do
    if [[ ! -f "$manifest" || ! -s "$manifest" || ! -r "$manifest" ]]; then
        echo "Missing, empty or unreadable manifest: $manifest. Set TRAIN_DATA and VAL_DATA." >&2
        exit 1
    fi
done
if [[ "$train_data" -ef "$val_data" ]]; then
    echo "TRAIN_DATA and VAL_DATA must point to different files." >&2
    exit 1
fi

# Prefer the installed entry point, with support for older FunASR layouts.
train_tool="${TRAIN_TOOL:-$(command -v funasr-train-ds)}"
if [[ -z "$train_tool" ]] && command -v funasr >/dev/null; then
    bin_dir=$(dirname "$(command -v funasr)")
    for path in "$bin_dir/train_ds.py" "$bin_dir"/../lib/python*/site-packages/funasr/bin/train_ds.py; do
        if [[ -f "$path" ]]; then
            train_tool="$path"
            break
        fi
    done
fi
if [[ ! -f "$train_tool" || ! -r "$train_tool" ]]; then
    echo "Install FunASR or set TRAIN_TOOL to the path of funasr/bin/train_ds.py." >&2
    exit 1
fi
echo "Using funasr trainer: ${train_tool}"

# Shell quoting keeps each path in one argument. Hydra also needs quotes
# around the value for Unicode and punctuation. Only backslashes before
# a quote (including the closing quote) need to be doubled.
hydra_path() {
    printf '%s\n' "$1" | sed -E 's/(\\*)"/\1\1\\"/g; s/(\\+)$/\1\1/; s/^/"/; s/$/"/'
}

# exp output dir
output_dir="./outputs"
log_file="${output_dir}/log.txt"

deepspeed_config=${workspace}/deepspeed_conf/ds_stage1.json

mkdir -p "${output_dir}" || exit 1
echo "log_file: ${log_file}"

torchrun \
    --nnodes "${WORLD_SIZE:-1}" \
    --nproc_per_node "$gpu_num" \
    --node_rank "${RANK:-0}" \
    --master_addr "${MASTER_ADDR:-127.0.0.1}" \
    --master_port "${MASTER_PORT:-26669}" \
"${train_tool}" \
++model="${model_name_or_model_dir}" \
++trust_remote_code=true \
++train_data_set_list="$(hydra_path "$train_data")" \
++valid_data_set_list="$(hydra_path "$val_data")" \
++dataset_conf.data_split_num=1 \
++dataset_conf.batch_sampler="BatchSampler" \
++dataset_conf.batch_size=6000  \
++dataset_conf.sort_size=1024 \
++dataset_conf.batch_type="token" \
++dataset_conf.num_workers=4 \
++train_conf.max_epoch=50 \
++train_conf.log_interval=1 \
++train_conf.resume=true \
++train_conf.validate_interval=2000 \
++train_conf.save_checkpoint_interval=2000 \
++train_conf.keep_nbest_models=20 \
++train_conf.avg_nbest_model=10 \
++train_conf.use_deepspeed=false \
++train_conf.deepspeed_config="$(hydra_path "$deepspeed_config")" \
++optim_conf.lr=0.0002 \
++output_dir="${output_dir}" &> "${log_file}"
