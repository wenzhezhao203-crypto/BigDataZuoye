# CoSER 五角色训练数据

在本机 `D:\SFT\datasets\coser_personas` 中，每个角色有 1,000 条训练样本和 20 条独立验证样本。数据为英文 ShareGPT JSON，包含角色设定、场景及前文，以及目标角色的一次回复。一个原始场景可产出多条样本。构建时排除环境和发言者预测任务、过滤上游标记的敏感场景、移除方括号内的内心独白，保留角色台词和可见动作。

| 角色 | LLaMA-Factory 训练集 | 验证集 |
| --- | --- | --- |
| Harry Dresden | `coser_harry_dresden_train` | `coser_harry_dresden_validation` |
| Rose Hathaway | `coser_rose_hathaway_train` | `coser_rose_hathaway_validation` |
| Eragon | `coser_eragon_train` | `coser_eragon_validation` |
| Sookie Stackhouse | `coser_sookie_stackhouse_train` | `coser_sookie_stackhouse_validation` |
| Aelin Ashryver Whitethorn Galathynius | `coser_aelin_train` | `coser_aelin_validation` |

在 LLaMA-Factory 配置中将 `dataset_dir` 指向 `D:/SFT/datasets/coser_personas`，并分别设置 `dataset`、`eval_dataset` 和不同的 `output_dir`。沿用 Qwen3-1.7B 的 4-bit 配置与 `qwen3_nothink` 模板，去掉试训配置中的 `max_samples: 100`，可使用完整训练集。每个角色单独提交一次训练。

复现时，将仓库中的两个 `scripts` 文件放到 `D:\SFT\scripts`，用该目录下已安装 `requests` 和 `tokenizers` 的虚拟环境先运行 `fetch_coser_books.py`，再运行 `build_coser_personas.py`。构建依赖 `D:\SFT\models\Qwen3-1.7B\tokenizer.json`。每份数据的来源文件记录书名、情节与轮次，`manifest.json` 汇总样本和场景数量。训练与验证按 CoSER 的逐书情节切分，并检查回复和场景的哈希交叉。

数据源见 [CoSER](https://huggingface.co/datasets/Neph0s/CoSER)。原书数据与导出的对话保存在本机。

## 五个独立适配器

在仓库目录用 `D:\SFT\.venv\Scripts\python.exe scripts/train_coser_personas.py` 启动训练队列。脚本从已有的 Qwen3-1.7B 权重复制四份模型目录并校验文件，每个角色训练 1 个 epoch。运行中断时，重新执行会跳过已完成角色，并尝试从当前角色最新检查点恢复。配置和日志分别保存在 `D:\SFT\configs\personas` 和 `D:\SFT\logs\personas`。

五个训练全部完成后，运行 `scripts/start_coser_personas.ps1` 启动本地推理，再以 `ROLEPLAY_PROVIDER=local` 启动 Gradio。训练结果位于 `D:\SFT\outputs\personas`。推理时这些适配器共用一份相同的底座权重，每次请求由角色卡的 `model_id` 选中独立适配器。默认监听 8000 端口。
