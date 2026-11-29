# MiniMax H3 兩階段圖生影片

MadJoker 先用 Krea 2（偶爾用 MOSS）生成首幀，也會將 MOSS 底圖交給 Krea 2 圖生圖。影片階段使用 H3 Eros Max INT8 和 LokkenJP 的 Simple v4b 工作流。提示詞描述畫面、動作、鏡頭及聲音，指定動作的時間與位置可協助模型對齊。長影片則由多個 10–15 秒片段在 DaVinci Resolve 剪接。作者的 Krea 2 工作流未公開，可用 PromptDB 的 Krea2 工作流或自己的圖片作首幀。[Civitai 原文](https://civitai.red/articles/39835/my-approach-to-my-minimax-h3-content)

| 階段 | v4b 如何處理 |
| --- | --- |
| 首幀與條件 | 依最終尺寸裁切圖片，將它作為第 0 幀引導，同時注入兩階段。Qwen3-VL 編碼提示詞。 |
| 第一階段 | 低解析度聯合採樣影片與音訊 latent，預設 LCM、simple、8 步。 |
| 第二階段 | LBH 2D 放大影片 latent，以 linear_quadratic、3 步、denoise 0.30 細化。 |
| 解碼與輸出 | 用各自的 VAE 解碼影像及第一階段音訊。Lokken VideoTools 與 Save Video 輸出 24 FPS MP4。原版可在解碼後額外使用 RTX 超解析。 |

## 在 Colab 開啟

1. 執行 [ComfyUI PromptDB notebook](https://colab.research.google.com/github/JackChen6203/Google-Colab_Notebooks/blob/codex/colab-promptdb/ComfyUI_PromptDB.ipynb)。首次會從固定版本抓取 v4b 並驗證 SHA-256，將調整後的 JSON 存入 Drive 的 `workflows`。以後沿用同名檔案。
2. 在 Colab 的 `/content/ComfyUI/custom_nodes` 安裝以下節點及各套件所列的 Python 依賴，然後重新啟動 ComfyUI。可使用既有的 ComfyUI Manager，或照各專案的安裝說明操作。
   - [ComfyUI-KJNodes](https://github.com/kijai/ComfyUI-KJNodes)
   - [rgthree-comfy](https://github.com/rgthree/rgthree-comfy)
   - [ComfyUI-H3-PowerLoraStack](https://github.com/cicalooo/ComfyUI-H3-PowerLoraStack)
   - [LBH MiniMax H3 Latent Upscaler](https://github.com/LBH-123-AI/Comfyui_Minimax_h3_latent_Upscaler)
   - [Lokken VideoTools](https://github.com/LordLocksley/ComfyUI-Lokken-VideoTools)
3. 依下表準備權重。開啟模型 Drive 快取時，`models/` 指 notebook 所設定 Drive 資料夾下的 `models/`。關閉時使用 `/content/ComfyUI/models/`。Notebook 自動下載選項只適用於既有 Krea2 權重。

| 位置 | 權重 |
| --- | --- |
| `models/diffusion_models/` | [ErosMax Compact W4/W6 INT8 checkpoint](https://huggingface.co/LokkenJP/TenEros_Max_optimized_learned/blob/main/10Eros_Max_8stepTurbo_v1.0_hybrid_activation_learned_compact_w4w6int8_14.50gb.safetensors) |
| `models/text_encoders/` | [Qwen3-VL 32B 15.35 GB encoder](https://huggingface.co/LokkenJP/TenEros_Max_optimized_learned/blob/main/text_encoder/qwen3vl_32b_minimax_h3_native_w4g128_w6protected_15.35gb.safetensors)，CLIPLoader 類型為 `minimax` |
| `models/vae/` | [MT video VAE](https://huggingface.co/Kijai/MiniMax-H3-experimental/blob/main/minimax_h3_mt_video_vae_int8_convrot.safetensors) 與 [audio VAE](https://huggingface.co/Comfy-Org/MiniMax-H3/blob/main/vae/minimax_h3_audio_vae_fp32.safetensors) |
| `models/latent_upscale_models/` | [LBH 2D latent upscaler](https://huggingface.co/LBH-123-AI/Minimax_h3_latent_Upscaler/blob/main/minimax_h3_latent_upscaler_2d_conv_v1/minimax_h3_latent_upscaler_2d_conv_v1_fp16.safetensors) |
| `models/vae_approx/` | [taeh3_2d_kijai.safetensors](https://huggingface.co/Kijai/MiniMax-H3-experimental/tree/main)，供 KJNodes 採樣預覽使用 |

4. 在 ComfyUI 的 Workflows → PromptDB-Drive 選 `MiniMax_H3_ErosMax_I2V_2Pass`，上傳首幀並填入提示詞。預設先試 3 秒、0.3 MP 的第一階段，在 Preview 成功後關閉 `Preview - skip second pass` 執行完整流程。LoRA 預設關閉。

此整合版預設啟用 I2V、選用 Compact checkpoint，並省略 RTX 超解析以降低硬體依賴，保留第二階段的 latent 放大。模型及文字編碼器本身合計約 30 GB，實際生成還取決於 GPU、系統 RAM 與 CUDA 核心支援。Colab T4 上的完整生成尚未驗證。需要 RTX 超解析時可另行匯入 [LokkenJP 原始 v4b](https://huggingface.co/LokkenJP/TenEros_Max_optimized_learned/blob/51e87745d4f14a7122ea3eb05ac080ce9f7b8f21/SampleWorkFlowTwoPassOptimized/H3_Turbo_2Pass_ErosMax_v1_simple_v4b.json)，並準備 [Nvidia VFX 相容環境](https://github.com/Comfy-Org/ComfyUI_Nvidia_VFX_Nodes#requirements)。
