# q11: instruction tuning conversations with apache or mit license
Narrative: Instruction following or chat fine-tuning data released under a permissive license (apache-2.0, mit, cc-by). Instruction data with non-commercial or unknown license is partially relevant.
Documents to judge: 1

## q11 | doc 1 | mundo-ai/turn-benchmark-dev
Title: TurnBench - Dev Set
tasks: voice-activity-detection, audio-classification; languages: English; modalities: audio, text; license: other
TurnBench - Dev Set TurnBench is a benchmark for evaluating conversational turn-taking: end-of-turn and interruption detection on real annotated two-speaker conversations. This repository contains the development split: 38 English conversations, about 7.3 hours of audio, packaged as one row per conversation. Each row contains two time-aligned per-speaker audio streams plus three independent annotator tracks per speaker.

# q16: function calling and tool use conversations for agents
Narrative: Dialogues or examples where a model calls tools, APIs or functions (with schemas and calls). General agent benchmarks without tool calls are partially relevant.
Documents to judge: 1

## q16 | doc 1 | SeerRay-Lab/TAE-Bench
Title: TAE-Bench
tasks: image-text-to-text, text-generation, visual-question-answering, document-question-answering, table-question-answering, audio-text-to-text; languages: English; modalities: tabular, text, audio; license: other
TAE-Bench: Beyond Task Success — A Tool-Use Agent Efficiency Benchmark Give a model a real problem, a set of files and a set of tools, and let it complete the task on its own; check whether the final answer is correct, and label every tool call according to the task's evidence graph and rules. TAE-Bench evaluates LLM agents on 191 long-horizon multimodal tool-use tasks with real materials (receipts, charts, documents, spreadsheets, audio, code). Each task has an automatic
