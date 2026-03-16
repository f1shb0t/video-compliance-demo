"""
视频合规风险检测系统
使用 Claude (via Bedrock) 和 AWS Rekognition 进行多维度分析
"""

import streamlit as st
import boto3
import cv2
import base64
import json
import tempfile
import os
from typing import List, Tuple, Dict
from io import BytesIO
from PIL import Image

# AWS 配置
AWS_REGION = "us-east-1"
CLAUDE_MODEL_ID = "anthropic.claude-sonnet-4-20250514"

# 初始化 AWS 客户端
bedrock_runtime = boto3.client('bedrock-runtime', region_name=AWS_REGION)
rekognition = boto3.client('rekognition', region_name=AWS_REGION)


def extract_key_frames(video_path: str, num_frames: int = 6) -> List[Tuple[int, Image.Image]]:
    """
    从视频中提取关键帧

    Args:
        video_path: 视频文件路径
        num_frames: 要提取的帧数量

    Returns:
        包含 (帧编号, PIL Image) 的列表
    """
    cap = cv2.VideoCapture(video_path)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv2.CAP_PROP_FPS)

    # 均匀采样
    frame_indices = [int(total_frames * i / num_frames) for i in range(num_frames)]

    frames = []
    for idx in frame_indices:
        cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ret, frame = cap.read()
        if ret:
            # OpenCV 使用 BGR，转换为 RGB
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            pil_image = Image.fromarray(frame_rgb)
            frames.append((idx, pil_image))

    cap.release()
    return frames


def image_to_base64(image: Image.Image) -> str:
    """将 PIL Image 转换为 base64 字符串"""
    buffered = BytesIO()
    image.save(buffered, format="JPEG", quality=85)
    return base64.b64encode(buffered.getvalue()).decode('utf-8')


def analyze_with_claude(frames: List[Tuple[int, Image.Image]]) -> Dict:
    """
    使用 Claude 进行多模态合规风险分析

    Args:
        frames: 关键帧列表

    Returns:
        结构化的风险评估报告
    """
    # 构建消息内容
    content = [
        {
            "type": "text",
            "text": """请作为视频内容合规审核专家，分析这些视频关键帧中的合规风险。请从以下维度进行评估：

1. **人物肖像版权风险**：识别是否包含名人、公众人物，评估肖像权风险
2. **IP使用风险**：识别品牌logo、角色形象、影视剧截图等知识产权内容
3. **创意设计风险**：评估是否存在抄袭嫌疑、敏感内容等

请以 JSON 格式返回分析结果，格式如下：
{
    "overall_risk_level": "高/中/低",
    "summary": "整体风险概述",
    "risks": [
        {
            "category": "风险类别",
            "risk_level": "高/中/低",
            "description": "具体风险描述",
            "evidence": "在哪些帧中发现",
            "recommendation": "建议措施"
        }
    ],
    "frame_analysis": [
        {
            "frame_number": 帧编号,
            "findings": "该帧的具体发现"
        }
    ]
}"""
        }
    ]

    # 添加所有关键帧图片
    for frame_idx, image in frames:
        content.append({
            "type": "image",
            "source": {
                "type": "base64",
                "media_type": "image/jpeg",
                "data": image_to_base64(image)
            }
        })

    # 调用 Bedrock Claude API
    try:
        response = bedrock_runtime.invoke_model(
            modelId=CLAUDE_MODEL_ID,
            body=json.dumps({
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": 4096,
                "messages": [
                    {
                        "role": "user",
                        "content": content
                    }
                ]
            })
        )

        response_body = json.loads(response['body'].read())
        result_text = response_body['content'][0]['text']

        # 尝试解析 JSON
        try:
            # 提取 JSON 部分（可能包含在 markdown 代码块中）
            if "```json" in result_text:
                json_start = result_text.find("```json") + 7
                json_end = result_text.find("```", json_start)
                result_text = result_text[json_start:json_end].strip()
            elif "```" in result_text:
                json_start = result_text.find("```") + 3
                json_end = result_text.find("```", json_start)
                result_text = result_text[json_start:json_end].strip()

            result = json.loads(result_text)
        except json.JSONDecodeError:
            # 如果无法解析 JSON，返回原始文本
            result = {
                "overall_risk_level": "未知",
                "summary": result_text,
                "risks": [],
                "frame_analysis": []
            }

        return result

    except Exception as e:
        st.error(f"Claude 分析失败: {str(e)}")
        return {
            "overall_risk_level": "错误",
            "summary": f"分析过程中出现错误: {str(e)}",
            "risks": [],
            "frame_analysis": []
        }


def analyze_with_rekognition(image: Image.Image) -> Dict:
    """
    使用 AWS Rekognition 进行人脸和名人识别

    Args:
        image: PIL Image 对象

    Returns:
        Rekognition 分析结果
    """
    # 转换图片为字节
    buffered = BytesIO()
    image.save(buffered, format="JPEG")
    image_bytes = buffered.getvalue()

    results = {
        "faces": [],
        "celebrities": []
    }

    try:
        # 人脸检测
        face_response = rekognition.detect_faces(
            Image={'Bytes': image_bytes},
            Attributes=['ALL']
        )
        results["faces"] = face_response.get('FaceDetails', [])

        # 名人识别
        celeb_response = rekognition.recognize_celebrities(
            Image={'Bytes': image_bytes}
        )
        results["celebrities"] = celeb_response.get('CelebrityFaces', [])

    except Exception as e:
        st.warning(f"Rekognition 分析出错: {str(e)}")

    return results


def display_risk_badge(risk_level: str):
    """显示风险等级徽章"""
    colors = {
        "高": "🔴",
        "中": "🟡",
        "低": "🟢",
        "未知": "⚪",
        "错误": "⚫"
    }
    return colors.get(risk_level, "⚪") + " " + risk_level


def main():
    st.set_page_config(
        page_title="视频合规风险检测系统",
        page_icon="🎬",
        layout="wide"
    )

    st.title("🎬 视频合规风险检测系统")
    st.markdown("**基于 Claude + AWS Rekognition 的智能分析**")

    # 侧边栏 - 上传视频
    with st.sidebar:
        st.header("📤 上传视频")
        uploaded_file = st.file_uploader(
            "选择视频文件",
            type=['mp4', 'mov', 'avi'],
            help="支持 mp4、mov、avi 格式"
        )

        num_frames = st.slider(
            "关键帧提取数量",
            min_value=3,
            max_value=12,
            value=6,
            help="从视频中提取的关键帧数量"
        )

        analyze_button = st.button("🚀 开始分析", type="primary", use_container_width=True)

    # 主界面
    if uploaded_file is None:
        st.info("👈 请在左侧上传视频文件开始分析")

        # 显示使用说明
        with st.expander("📖 使用说明"):
            st.markdown("""
            ### 功能介绍

            本系统通过 AI 技术对视频内容进行合规风险检测：

            1. **Claude 多模态分析** 🤖
               - 人物肖像版权风险识别
               - IP 使用风险检测（品牌、角色、影视剧等）
               - 创意设计风险评估

            2. **AWS Rekognition 分析** 👤
               - 人脸属性检测
               - 名人识别

            ### 使用步骤

            1. 点击左侧"上传视频"按钮选择视频文件
            2. 调整关键帧提取数量（建议 6-8 帧）
            3. 点击"开始分析"按钮
            4. 查看分析结果和风险评估
            """)

        return

    # 开始分析
    if analyze_button:
        with st.spinner("🎬 正在处理视频..."):
            # 保存上传的文件到临时目录
            with tempfile.NamedTemporaryFile(delete=False, suffix='.mp4') as tmp_file:
                tmp_file.write(uploaded_file.read())
                video_path = tmp_file.name

            try:
                # 提取关键帧
                st.info(f"⏳ 正在提取 {num_frames} 个关键帧...")
                frames = extract_key_frames(video_path, num_frames)

                if not frames:
                    st.error("❌ 无法从视频中提取关键帧，请检查视频格式")
                    return

                st.success(f"✅ 成功提取 {len(frames)} 个关键帧")

                # 存储到 session state
                st.session_state['frames'] = frames
                st.session_state['video_analyzed'] = True

            finally:
                # 清理临时文件
                if os.path.exists(video_path):
                    os.unlink(video_path)

    # 显示分析结果
    if st.session_state.get('video_analyzed'):
        frames = st.session_state['frames']

        # 显示关键帧预览
        st.subheader("🖼️ 关键帧预览")
        cols = st.columns(min(6, len(frames)))
        for idx, (frame_idx, image) in enumerate(frames[:6]):
            with cols[idx]:
                st.image(image, caption=f"帧 {frame_idx}", use_container_width=True)

        st.divider()

        # 创建两个标签页
        tab1, tab2 = st.tabs(["🤖 Claude 多模态分析", "👤 Rekognition 分析"])

        with tab1:
            st.subheader("Claude 合规风险分析")

            if 'claude_result' not in st.session_state:
                with st.spinner("🔍 Claude 正在分析视频内容..."):
                    claude_result = analyze_with_claude(frames)
                    st.session_state['claude_result'] = claude_result

            claude_result = st.session_state['claude_result']

            # 显示整体风险等级
            col1, col2 = st.columns([1, 3])
            with col1:
                st.metric("整体风险等级", display_risk_badge(claude_result.get('overall_risk_level', '未知')))
            with col2:
                st.info(claude_result.get('summary', '无分析结果'))

            # 显示详细风险列表
            if claude_result.get('risks'):
                st.subheader("📋 风险详情")
                for risk in claude_result['risks']:
                    with st.expander(f"{display_risk_badge(risk.get('risk_level', '未知'))} {risk.get('category', '未知风险')}"):
                        st.markdown(f"**风险描述:** {risk.get('description', 'N/A')}")
                        st.markdown(f"**证据来源:** {risk.get('evidence', 'N/A')}")
                        st.markdown(f"**建议措施:** {risk.get('recommendation', 'N/A')}")

            # 显示逐帧分析
            if claude_result.get('frame_analysis'):
                st.subheader("🎞️ 逐帧分析")
                for frame_info in claude_result['frame_analysis']:
                    st.markdown(f"**帧 {frame_info.get('frame_number', 'N/A')}:** {frame_info.get('findings', 'N/A')}")

        with tab2:
            st.subheader("AWS Rekognition 分析结果")

            if 'rekognition_results' not in st.session_state:
                with st.spinner("👁️ Rekognition 正在分析人脸和名人..."):
                    rekognition_results = []
                    for frame_idx, image in frames:
                        result = analyze_with_rekognition(image)
                        result['frame_idx'] = frame_idx
                        rekognition_results.append(result)
                    st.session_state['rekognition_results'] = rekognition_results

            rekognition_results = st.session_state['rekognition_results']

            # 统计信息
            total_faces = sum(len(r['faces']) for r in rekognition_results)
            total_celebs = sum(len(r['celebrities']) for r in rekognition_results)

            col1, col2 = st.columns(2)
            with col1:
                st.metric("检测到的人脸总数", total_faces)
            with col2:
                st.metric("识别到的名人总数", total_celebs)

            # 显示名人识别结果
            if total_celebs > 0:
                st.subheader("⭐ 名人识别")
                for result in rekognition_results:
                    if result['celebrities']:
                        st.markdown(f"**帧 {result['frame_idx']}:**")
                        for celeb in result['celebrities']:
                            confidence = celeb.get('MatchConfidence', 0)
                            name = celeb.get('Name', '未知')
                            st.write(f"- {name} (置信度: {confidence:.1f}%)")

            # 显示人脸检测详情
            st.subheader("👥 人脸检测详情")
            for idx, result in enumerate(rekognition_results):
                if result['faces']:
                    with st.expander(f"帧 {result['frame_idx']} - 检测到 {len(result['faces'])} 个人脸"):
                        for face_idx, face in enumerate(result['faces']):
                            st.markdown(f"**人脸 {face_idx + 1}:**")
                            col1, col2, col3 = st.columns(3)

                            with col1:
                                age_range = face.get('AgeRange', {})
                                st.write(f"年龄范围: {age_range.get('Low', 'N/A')}-{age_range.get('High', 'N/A')}")
                                gender = face.get('Gender', {})
                                st.write(f"性别: {gender.get('Value', 'N/A')} ({gender.get('Confidence', 0):.1f}%)")

                            with col2:
                                emotions = face.get('Emotions', [])
                                if emotions:
                                    top_emotion = max(emotions, key=lambda x: x.get('Confidence', 0))
                                    st.write(f"主要情绪: {top_emotion.get('Type', 'N/A')}")

                            with col3:
                                smile = face.get('Smile', {})
                                st.write(f"微笑: {'是' if smile.get('Value') else '否'}")
                                sunglasses = face.get('Sunglasses', {})
                                st.write(f"墨镜: {'是' if sunglasses.get('Value') else '否'}")

        # 重新分析按钮
        st.divider()
        if st.button("🔄 重新分析"):
            # 清除分析结果
            if 'claude_result' in st.session_state:
                del st.session_state['claude_result']
            if 'rekognition_results' in st.session_state:
                del st.session_state['rekognition_results']
            st.rerun()


if __name__ == "__main__":
    main()
