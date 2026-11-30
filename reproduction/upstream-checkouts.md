# Upstream framework checkouts

The table records the upstream revisions used in the embedded framework checkouts. Local experiment tests, results, and dependency records are tracked at their original paths in the study repository.

## Restore a checkout

From the root of a fresh study clone, run the PowerShell commands below with the directory, upstream URL, and commit from the relevant row. Restore parent directories before any checkouts listed inside them.

```powershell
$checkout = '<directory from the table>'
$upstream = '<upstream repository URL>'
$revision = '<full commit SHA>'

New-Item -ItemType Directory -Force -Path $checkout | Out-Null
git -C $checkout init
git -C $checkout fetch --no-tags --depth=1 $upstream $revision
git -C $checkout switch --detach FETCH_HEAD
```

The checkout leaves the local experiment files in place. The study's `.gitignore` excludes imported upstream files. To add a new local experiment file inside a checkout, use `git add -f -- <file>` from the study root.

## Pinned revisions

| Directory | Upstream repository | Commit |
| --- | --- | --- |
| `reproduction/step11_metamorphic_testing/MR_05_CrewAI/crewAI` | [crewAIInc/crewAI](https://github.com/crewAIInc/crewAI) | [`441ea7fc02b73041aaf70bd8b48cf9e47bd22d17`](https://github.com/crewAIInc/crewAI/commit/441ea7fc02b73041aaf70bd8b48cf9e47bd22d17) |
| `reproduction/step11_metamorphic_testing/MR_05_CrewAI/crewAI/crewAI_buggy` | [crewAIInc/crewAI](https://github.com/crewAIInc/crewAI) | [`749fe85325e3cf6df79e7bc39e67992b62ba724c`](https://github.com/crewAIInc/crewAI/commit/749fe85325e3cf6df79e7bc39e67992b62ba724c) |
| `reproduction/step11_metamorphic_testing/MR_05_CrewAI/crewAI_buggy` | [crewAIInc/crewAI](https://github.com/crewAIInc/crewAI) | [`749fe85325e3cf6df79e7bc39e67992b62ba724c`](https://github.com/crewAIInc/crewAI/commit/749fe85325e3cf6df79e7bc39e67992b62ba724c) |
| `reproduction/step11_metamorphic_testing/MR_05_CrewAI/crewAI_fixed` | [crewAIInc/crewAI](https://github.com/crewAIInc/crewAI) | [`878a98463eebcda37d8aa8803b5e132dc0648c71`](https://github.com/crewAIInc/crewAI/commit/878a98463eebcda37d8aa8803b5e132dc0648c71) |
| `reproduction/step12_methodology_evaluation/EV_01_Haystack/haystack` | [deepset-ai/haystack](https://github.com/deepset-ai/haystack) | [`6fad0440ca0cb93656f4c1e82cee1cad232267f9`](https://github.com/deepset-ai/haystack/commit/6fad0440ca0cb93656f4c1e82cee1cad232267f9) |
| `reproduction/step12_methodology_evaluation/EV_01_Haystack/haystack_buggy` | [deepset-ai/haystack](https://github.com/deepset-ai/haystack) | [`24484ac6d545011ac681213a221bf2cac077844f`](https://github.com/deepset-ai/haystack/commit/24484ac6d545011ac681213a221bf2cac077844f) |
| `reproduction/step12_methodology_evaluation/EV_01_Haystack/haystack_fixed` | [deepset-ai/haystack](https://github.com/deepset-ai/haystack) | [`c70cf8a560366fef587a8d6ff4be6591ccd44623`](https://github.com/deepset-ai/haystack/commit/c70cf8a560366fef587a8d6ff4be6591ccd44623) |
| `reproduction/step12_methodology_evaluation/EV_02_LlamaIndex/llama_buggy` | [run-llama/llama_index](https://github.com/run-llama/llama_index) | [`40f467a6124eae18322abaa16c101e8a326c990c`](https://github.com/run-llama/llama_index/commit/40f467a6124eae18322abaa16c101e8a326c990c) |
| `reproduction/step12_methodology_evaluation/EV_02_LlamaIndex/llama_fixed` | [run-llama/llama_index](https://github.com/run-llama/llama_index) | [`a3fb9c31c6b9aafded1cc1e1740e4be7079c2fe0`](https://github.com/run-llama/llama_index/commit/a3fb9c31c6b9aafded1cc1e1740e4be7079c2fe0) |
| `reproduction/step12_methodology_evaluation/EV_02_LlamaIndex/llama_index` | [run-llama/llama_index](https://github.com/run-llama/llama_index) | [`5f95c79fc38ba6f0e301ff29803449ce7ecb094b`](https://github.com/run-llama/llama_index/commit/5f95c79fc38ba6f0e301ff29803449ce7ecb094b) |
| `reproduction/step12_methodology_evaluation/EV_03_CrewAI/crewai_buggy` | [crewAIInc/crewAI](https://github.com/crewAIInc/crewAI) | [`a3287100077e33751fc6843c5a701808a2f31266`](https://github.com/crewAIInc/crewAI/commit/a3287100077e33751fc6843c5a701808a2f31266) |
| `reproduction/step12_methodology_evaluation/EV_03_CrewAI/crewai_fixed` | [crewAIInc/crewAI](https://github.com/crewAIInc/crewAI) | [`4f6dd2e7131a8a26901849f47ab2eb6f859e6fb4`](https://github.com/crewAIInc/crewAI/commit/4f6dd2e7131a8a26901849f47ab2eb6f859e6fb4) |
| `reproduction/step12_methodology_evaluation/EV_04_OpenAI_Agents/agents_buggy` | [openai/openai-agents-python](https://github.com/openai/openai-agents-python) | [`5f9f4f09c3fe840b5a4c09bdbbf6f0b1239bf0ec`](https://github.com/openai/openai-agents-python/commit/5f9f4f09c3fe840b5a4c09bdbbf6f0b1239bf0ec) |
| `reproduction/step12_methodology_evaluation/EV_04_OpenAI_Agents/agents_fixed` | [openai/openai-agents-python](https://github.com/openai/openai-agents-python) | [`97af3c6d67143e0afc9157e89d7a2fe10d511eca`](https://github.com/openai/openai-agents-python/commit/97af3c6d67143e0afc9157e89d7a2fe10d511eca) |
| `reproduction/step12_methodology_evaluation/EV_04_OpenAI_Agents/openai_agents` | [openai/openai-agents-python](https://github.com/openai/openai-agents-python) | [`64fbde5d02b42ae5f9db668eb0184cdb3fc9d775`](https://github.com/openai/openai-agents-python/commit/64fbde5d02b42ae5f9db668eb0184cdb3fc9d775) |
| `reproduction/step12_methodology_evaluation/EV_05_LlamaIndex/llama_buggy` | [run-llama/llama_index](https://github.com/run-llama/llama_index) | [`af57d860315eab4790445e3cf6bab7eb49fbc3c7`](https://github.com/run-llama/llama_index/commit/af57d860315eab4790445e3cf6bab7eb49fbc3c7) |
| `reproduction/step12_methodology_evaluation/EV_05_LlamaIndex/llama_fixed` | [run-llama/llama_index](https://github.com/run-llama/llama_index) | [`487c1bf9b4cff52b911a2b91ba9d795adc927e1d`](https://github.com/run-llama/llama_index/commit/487c1bf9b4cff52b911a2b91ba9d795adc927e1d) |

