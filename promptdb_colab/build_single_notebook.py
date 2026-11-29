"""Build the primary all-in-one Krea2 + Drive + Cloudflare entry."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
cells = []


def cell(kind, source):
    value = {'cell_type': kind, 'id': f'krea2-single-{len(cells)}', 'metadata': {}, 'source': source.splitlines(True)}
    if kind == 'code':
        compile(source, '<notebook>', 'exec')
        value.update(execution_count=None, outputs=[])
    cells.append(value)


cell('markdown', '''# Krea2 PromptDB — Google Drive + Cloudflare
依序執行，或選「全部執行」。首次 Google Drive 掛載須自行授權。
所有安裝、模型檢查、ComfyUI 啟動與 Cloudflare 連線檢查都在 Colab 虛擬機執行，無須在電腦執行程式。
同一 runtime 已掛載 Drive 時直接沿用；新 runtime 可能需要 Google 再次授權，Notebook 無法保證永久免授權。
既有 Krea2 模型預設只核對檔案大小，不讀取完整內容、不要求既有驗證紀錄；此快速模式不能偵測同大小的內容損壞。勾選 force_verify_models 才完整重驗既有模型。新下載檔案一律驗證 SHA256。
直接載入 Drive 已有 JSON；Krea2 優先 prompts_krea2.json，Illustrious 優先 prompts.json。不生成提示庫檔案。
提示庫、工作流與自行上傳的模型一律從 Drive 讀取，不會跳出選檔視窗。
Cloudflare 連結公開此 runtime 的 ComfyUI；停止 runtime 後網址失效。
MiniMax H3 兩階段圖生影片會匯入至 PromptDB-Drive，首次使用前請依 [MiniMax H3 指南](https://github.com/JackChen6203/Google-Colab_Notebooks/blob/codex/colab-promptdb/promptdb_colab/MINIMAX_H3.md) 準備模型與自訂節點。
''')
cell('code', '''# @title 1. 選項與環境安裝
store_models_on_drive = True # @param {type:"boolean"}
download_krea2_models = True # @param {type:"boolean"}
force_verify_models = False # @param {type:"boolean"}
drive_folder = "/content/drive/MyDrive/ComfyUI-PromptDB" # @param {type:"string"}
from pathlib import Path
import subprocess, sys, importlib.util, json
from google.colab import drive
import os
if os.path.ismount('/content/drive') and Path('/content/drive/MyDrive').is_dir():
    print('沿用目前 runtime 已掛載的 Google Drive。', flush=True)
else:
    print('正在掛載 Google Drive；新 runtime 可能需要您同意 Google 授權。', flush=True)
    drive.mount('/content/drive', force_remount=False)
PRIVATE = Path(drive_folder)
PRIVATE.mkdir(parents=True, exist_ok=True)
for relative in ('output', 'models/checkpoints', 'models/diffusion_models', 'models/text_encoders', 'models/vae', 'models/loras', 'workflows', 'user-db/illustrious'):
    (PRIVATE / relative).mkdir(parents=True, exist_ok=True)
print('Drive folders ready:', PRIVATE)
REPO = Path('/content/Google-Colab_Notebooks')
COMFY = Path('/content/ComfyUI')
def run(*args):
    subprocess.run([str(arg) for arg in args], check=True)
if not REPO.exists():
    run('git', 'clone', '--branch', 'codex/colab-promptdb', '--single-branch', 'https://github.com/JackChen6203/Google-Colab_Notebooks.git', REPO)
else:
    run('git', '-C', REPO, 'pull', '--ff-only')
if not COMFY.exists():
    run('git', 'clone', 'https://github.com/Comfy-Org/ComfyUI.git', COMFY)
def module(name):
    spec = importlib.util.spec_from_file_location(name, REPO / 'promptdb_colab' / (name + '.py'))
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result
setup = module('setup')
store = module('prompt_store')
for example in (REPO / 'promptdb_colab/examples/workflows').glob('*.json'):
    destination = PRIVATE / 'workflows' / example.name
    if not destination.exists():
        destination.write_bytes(example.read_bytes())
minimax_h3 = module('minimax_h3')
try:
    print('MiniMax H3 workflow:', minimax_h3.seed(PRIVATE / 'workflows'), flush=True)
except (OSError, ValueError) as error:
    print('MiniMax H3 工作流匯入失敗，繼續啟動 PromptDB：', error, flush=True)
print('Persistent workflow files:', [p.name for p in (PRIVATE / 'workflows').glob('*.json')])
if store_models_on_drive:
    setup.configure_model_cache(COMFY, PRIVATE / 'models')
run(sys.executable, '-m', 'pip', 'install', '-r', COMFY / 'requirements.txt')
''')
cell('markdown', '''## 2. 載入 Drive 並自動啟動 ComfyUI + Cloudflare Tunnel
執行下方儲存格會先載入提示庫、工作流及模型，接著安裝 cloudflared、啟動 ComfyUI 與公開 Tunnel。
等到出現 `COMFYUI_URL: https://….trycloudflare.com` 與「開啟 ComfyUI（Cloudflare Tunnel）」連結，即可直接進入。
如果仍在模型檢查／下載階段，Tunnel 尚未啟動；不需要點連結才啟動伺服器。
''')
cell('code', '''# @title 2. 載入 Drive + 啟動 ComfyUI 與 Cloudflare Tunnel
setup.install(COMFY, preserve_existing=True, seed_examples=False)
def load_database(database):
    try:
        selected = store.select_existing(PRIVATE / 'user-db', database)
    except (ValueError, UnicodeError, OSError) as error:
        print(database, '提示庫載入失敗：', error, flush=True)
        print('保留原始檔案，不建立預設檔；繼續啟動 ComfyUI。此提示庫本次未啟用。', flush=True)
        return
    if selected is None:
        print(database, 'No Drive JSON found; no file created.', flush=True)
        return
    try:
        store.activate(COMFY, selected, database)
    except (ValueError, UnicodeError, OSError) as error:
        print(database, '提示庫連結失敗：', selected, error, flush=True)
        print('此提示庫本次未更新；繼續啟動 ComfyUI。', flush=True)
        return
    print(database, 'Drive database:', selected, selected.stat().st_size, 'bytes', flush=True)
load_database('krea2')
load_database('illustrious')
setup.configure_web_navigation(COMFY)
print('Loading Drive workflows...', flush=True)
setup.import_workflows(COMFY, PRIVATE / 'workflows')
if download_krea2_models:
    print('Krea2 models: existing files use size-only checks unless force_verify_models=True; missing files will download.', flush=True)
    setup.download_models(COMFY, REPO / 'promptdb_colab/models.krea2.json', force_verify=force_verify_models)
print('Model directory:', (COMFY / 'models').resolve())
for model in sorted((PRIVATE / 'models').rglob('*.safetensors')):
    print('Available Drive model:', model.relative_to(PRIVATE), model.stat().st_size, 'bytes')
print('Workflow: PromptDB-Drive/Krea2_PromptDB_Quick_Test')
print('Starting ComfyUI server and Cloudflare automatically...', flush=True)
import shutil, urllib.request, runpy
from IPython.display import display, HTML
if not shutil.which('cloudflared'):
    package = Path('/content/cloudflared.deb')
    urllib.request.urlretrieve('https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64.deb', package)
    run('dpkg', '-i', package)
resume = module('resume_test')
url = resume.main(verify_sample=False, output_directory=PRIVATE / 'output')
import html
display(HTML('<a target="_blank" href="' + html.escape(url, quote=True) + '">開啟 ComfyUI（Cloudflare Tunnel）</a>'))
print('首次請選工作流程 → PromptDB-Drive → Krea2_PromptDB_Quick_Test，再按執行。')
''')
cell('markdown', '''## 3. 前景服務監控與斷線診斷
「全部執行」會進入此格持續監控實際生成佇列；可同時使用上方 Cloudflare 網址。
佇列變更記錄保存在 Drive 的 logs/session-monitor.jsonl；本機服務無回應時另保存服務日誌尾端。
這不是繞過閒置限制的保活：無法阻止 Google 回收 runtime、配額耗盡或最長執行時間限制，也無法在虛擬機被強制刪除後補寫日誌。
按停止只結束監控；結束使用時請在 Colab 主動中斷並刪除 runtime，以停止 GPU 用量。
''')
cell('code', '''# @title 3. 持續監控 ComfyUI 生成佇列（不能阻止 Colab 回收）
monitor = module('monitor')
monitor.watch(PRIVATE)
''')
notebook = {'nbformat': 4, 'nbformat_minor': 5, 'metadata': {'accelerator': 'GPU', 'colab': {'gpuType': 'T4', 'provenance': []}, 'kernelspec': {'name': 'python3', 'display_name': 'Python 3'}, 'language_info': {'name': 'python'}}, 'cells': cells}
(ROOT / 'ComfyUI_PromptDB.ipynb').write_text(json.dumps(notebook, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
