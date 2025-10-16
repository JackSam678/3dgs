#!/bin/bash

# 设置默认参数
CUDA_VISIBLE_DEVICES=0
INPUT_DIR="/home/btl/桌面/CF-3DGS/data/MP4/CDCR.mp4"
OUTPUT_DIR="/home/btl/桌面/CF-3DGS/data/MP4/CDCR/"
OUT_NUM=0
OVERLAP=10
CAMREA_MODEL="SINGLE"  # SINGLE,AUTO 两种模式
IMAGE_OPSIONS="SIMPLE_PINHOLE"  # OPENCV（推荐）,SIMPLE_PINHOLE
random_number=$(head -20 /dev/urandom | cksum | cut -c 1-4)
FOVIMAGE="no"  # 输入是否为全景图
USE_LOFTR="no"  # 是否使用loftr

# 处理LOFTR参数
if [ "$USE_LOFTR" == "yes" ]; then
  NO_LOFTR=""
else
  NO_LOFTR="--noloftr"
fi

# 显示参数配置
echo "======================================"
echo "          配置参数信息                "
echo "======================================"
echo "全景图处理: $FOVIMAGE"
echo "输入视频路径: $INPUT_DIR"
echo "输出根目录: $OUTPUT_DIR"
echo "输出编号: $OUT_NUM"
echo "是否使用LOFTR: $USE_LOFTR"
echo "相机模型: $CAMREA_MODEL"
echo "图像参数: $IMAGE_OPSIONS"
echo "随机端口: $random_number"
echo "CUDA设备: $CUDA_VISIBLE_DEVICES"
echo "======================================"

# 等待用户确认
read -p "按Ctrl-C终止，按回车键继续..."

# 检查输入视频是否存在
if [ ! -f "$INPUT_DIR" ]; then
    echo "错误: 输入视频文件不存在 - $INPUT_DIR"
    exit 1
fi

# 创建输出目录
mkdir -p "$OUTPUT_DIR" || { echo "错误: 无法创建输出目录 $OUTPUT_DIR"; exit 1; }

# 视频抽帧处理
if [ "$FOVIMAGE" == "yes" ]; then
  V2I_P="$OUTPUT_DIR/360images"
else
  V2I_P="$OUTPUT_DIR/input"
fi

echo "开始视频抽帧处理..."
if [ -d "$V2I_P" ]; then
  read -p "抽帧目录已存在，是否删除并重新抽帧？(y/n): " DELETE_360FOLDER
  if [ "$DELETE_360FOLDER" == "y" ] || [ "$DELETE_360FOLDER" == "Y" ]; then
    rm -rf "$V2I_P" || { echo "错误: 无法删除目录 $V2I_P"; exit 1; }
    mkdir -p "$V2I_P"
    ffmpeg -i "$INPUT_DIR" -f image2 -r 1 -qscale:v 2 "$V2I_P/IMG_%03d.jpg"
    if [ $? -ne 0 ]; then
      echo "错误: ffmpeg抽帧失败"
      exit 1
    fi
  else
    echo "跳过视频抽帧步骤"
  fi
else
  mkdir -p "$V2I_P"
  ffmpeg -i "$INPUT_DIR" -f image2 -r 1 -qscale:v 2 "$V2I_P/IMG_%03d.jpg"
  if [ $? -ne 0 ]; then
    echo "错误: ffmpeg抽帧失败"
    exit 1
  fi
fi

# 全景图转换处理
if [ "$FOVIMAGE" == "yes" ]; then
  echo "开始全景图转换..."
  if [ -d "$OUTPUT_DIR/input" ]; then
    read -p "输入目录已存在，是否删除并重新转换？(y/n): " DELETE_INPUTFOLDER
    if [ "$DELETE_INPUTFOLDER" == "y" ] || [ "$DELETE_INPUTFOLDER" == "Y" ]; then
      rm -rf "$OUTPUT_DIR/input" || { echo "错误: 无法删除目录 $OUTPUT_DIR/input"; exit 1; }
      mkdir -p "$OUTPUT_DIR/input"
      /mnt/tzn/cubeMap/build/panorama2CubeMap "$OUTPUT_DIR/360images/" "$OUTPUT_DIR/input/"
      if [ $? -ne 0 ]; then
        echo "错误: 全景图转换失败"
        exit 1
      fi
    else
      echo "跳过全景图转换步骤"
    fi
  else
    mkdir -p "$OUTPUT_DIR/input"
    /mnt/tzn/cubeMap/build/panorama2CubeMap "$OUTPUT_DIR/360images/" "$OUTPUT_DIR/input/"
    if [ $? -ne 0 ]; then
      echo "错误: 全景图转换失败"
      exit 1
    fi
  fi
fi

# 高斯重建处理
echo "开始3D高斯重建..."
GS_OUTPUT_DIR="$OUTPUT_DIR/output/$OUT_NUM"
mkdir -p "$GS_OUTPUT_DIR" || { echo "错误: 无法创建重建输出目录"; exit 1; }

# 执行转换脚本
echo "运行convert.py..."
CUDA_VISIBLE_DEVICES=$CUDA_VISIBLE_DEVICES python /home/btl/桌面/CF-3DGS/convert.py -s "$OUTPUT_DIR" $NO_LOFTR
if [ $? -ne 0 ]; then
  echo "错误: convert.py执行失败"
  exit 1
fi

# 执行训练脚本
echo "运行train.py..."
CUDA_VISIBLE_DEVICES=$CUDA_VISIBLE_DEVICES python /home/btl/桌面/CF-3DGS/train.py \
  -s "$OUTPUT_DIR" \
  -m "$GS_OUTPUT_DIR" \
  --port "$random_number" \
  --save_iterations 30000 \
  --camera_model "$CAMREA_MODEL" \
  --image_options "$IMAGE_OPSIONS"

if [ $? -ne 0 ]; then
  echo "错误: train.py执行失败"
  exit 1
fi

# 完成提示
echo "======================================"
echo "所有处理已完成！"
echo "最终输出目录: $GS_OUTPUT_DIR"
echo "======================================"
    