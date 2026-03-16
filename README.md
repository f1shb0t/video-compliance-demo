# 🎬 视频合规风险检测系统

基于 **Claude 多模态 AI** 和 **AWS Rekognition** 的智能视频内容合规分析系统。

## 📋 功能特性

### 1. 🤖 Claude 多模态分析
通过 AWS Bedrock 调用 Claude Sonnet 4 进行深度内容分析：
- **人物肖像版权风险**：识别名人、公众人物，评估肖像权风险
- **IP 使用风险**：检测品牌 logo、角色形象、影视剧截图等知识产权内容
- **创意设计风险**：评估抄袭嫌疑、敏感内容等合规问题
- 生成结构化的风险评估报告，包含风险等级、证据和建议措施

### 2. 👤 AWS Rekognition 分析
利用 AWS 的计算机视觉服务进行：
- **人脸检测**：识别人脸位置、年龄范围、性别、情绪等属性
- **名人识别**：自动识别视频中出现的名人及置信度

### 3. 🎨 友好的用户界面
- 基于 Streamlit 构建的直观 Web 界面
- 支持 mp4、mov、avi 等主流视频格式
- 实时预览提取的关键帧
- 双标签页展示不同维度的分析结果
- 风险等级可视化标注（🔴高 / 🟡中 / 🟢低）

## 🚀 快速开始

### 环境要求
- Python 3.8+
- AWS 账号（配置了 Bedrock 和 Rekognition 访问权限）
- AWS 凭证配置（推荐使用 EC2 实例角色或 AWS CLI 配置）

### 安装步骤

1. **克隆项目**
```bash
git clone https://github.com/your-username/video-compliance-demo.git
cd video-compliance-demo
```

2. **安装依赖**
```bash
pip install -r requirements.txt
```

3. **配置 AWS 凭证**

确保已配置 AWS 凭证，可以通过以下任一方式：

- **EC2 实例角色**（推荐）：在 EC2 实例上运行时自动获取
- **AWS CLI 配置**：
  ```bash
  aws configure
  ```
- **环境变量**：
  ```bash
  export AWS_ACCESS_KEY_ID=your_access_key
  export AWS_SECRET_ACCESS_KEY=your_secret_key
  export AWS_DEFAULT_REGION=us-east-1
  ```

确保 IAM 角色/用户具有以下权限：
- `bedrock:InvokeModel`
- `rekognition:DetectFaces`
- `rekognition:RecognizeCelebrities`

4. **启动应用**
```bash
streamlit run app.py
```

5. **访问界面**

浏览器会自动打开，如果没有，请访问：`http://localhost:8501`

## 📖 使用说明

### 分析视频

1. **上传视频**
   - 点击左侧边栏的"上传视频"按钮
   - 选择要分析的视频文件（支持 mp4、mov、avi）

2. **设置参数**
   - 调整"关键帧提取数量"滑块（建议 6-8 帧）
   - 帧数越多，分析越全面，但耗时也越长

3. **开始分析**
   - 点击"🚀 开始分析"按钮
   - 系统会自动提取关键帧并进行 AI 分析

4. **查看结果**
   - **关键帧预览**：查看提取的代表性帧
   - **Claude 分析**：查看整体风险等级、详细风险列表和逐帧分析
   - **Rekognition 分析**：查看人脸检测和名人识别结果

### 风险等级说明

- 🔴 **高风险**：存在明显的合规问题，建议立即处理
- 🟡 **中风险**：存在潜在风险，需要进一步审查
- 🟢 **低风险**：内容相对安全，无明显合规问题

## 🛠️ 技术架构

### 技术栈
- **前端框架**：Streamlit
- **AI 分析**：Claude Sonnet 4 (via AWS Bedrock)
- **计算机视觉**：AWS Rekognition
- **视频处理**：OpenCV
- **图像处理**：Pillow
- **AWS SDK**：Boto3

### 系统架构
```
用户上传视频
    ↓
OpenCV 提取关键帧
    ↓
    ├─→ Claude 多模态分析 (Bedrock)
    │   - 识别版权风险
    │   - 检测 IP 使用
    │   - 评估创意风险
    │
    └─→ Rekognition 分析
        - 人脸检测
        - 名人识别
    ↓
结果展示与风险报告
```

## ⚙️ 配置说明

### AWS 区域
默认使用 `us-east-1` 区域，可在 `app.py` 中修改：
```python
AWS_REGION = "us-east-1"
```

### Claude 模型
默认使用 `anthropic.claude-sonnet-4-20250514`，可根据需要调整：
```python
CLAUDE_MODEL_ID = "anthropic.claude-sonnet-4-20250514"
```

### 关键帧提取
默认提取 6 个关键帧，可在界面中动态调整（3-12 帧）。

## 📝 注意事项

1. **成本控制**：
   - Bedrock Claude 和 Rekognition 都是按使用量计费
   - 建议先用小视频测试，了解成本后再分析大文件

2. **性能优化**：
   - 视频越长、帧数越多，分析时间越长
   - 建议关键帧数量控制在 6-10 帧

3. **隐私安全**：
   - 上传的视频仅在内存和临时文件中处理
   - 分析完成后自动清理临时文件
   - AWS API 调用遵循 AWS 隐私政策

4. **权限要求**：
   - 确保 AWS 凭证具有必要的 IAM 权限
   - Bedrock 可能需要在控制台启用模型访问

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

## 📄 许可证

MIT License

## 📧 联系方式

如有问题或建议，欢迎通过 GitHub Issues 联系。

---

**⚠️ 免责声明**：本系统仅用于技术演示和教育目的，分析结果仅供参考。实际合规审核请咨询专业法律人士。
