# q02: Russian named entity recognition
Narrative: Token classification data with entity annotations (persons, organizations, locations, etc.) in Russian. Multilingual NER that includes Russian is partially relevant; Russian data for other tasks is not relevant.
Documents to judge: 7

## q02 | doc 1 | unimelb-nlp/wikiann
Title: WikiANN
tasks: token-classification; languages: English, Chinese, Spanish, French, German, Portuguese, Japanese, Arabic, Russian, Hindi, Italian, Korean, Vietnamese, Dutch, Indonesian, Turkish, Bengali, Polish, Thai, Tamil, Czech, Finnish, Telugu, Greek, Swedish, Persian, Romanian, Marathi, Ukrainian, Danish, Urdu, Hungarian, Hebrew, Malayalam, Bulgarian, Slovak, Catalan, Swahili, Lithuanian, Gujarati, and 133 more; modalities: text; license: unknown
Dataset Card for WikiANN Dataset Summary WikiANN (sometimes called PAN-X) is a multilingual named entity recognition dataset consisting of Wikipedia articles annotated with LOC (location), PER (person), and ORG (organisation) tags in the IOB2 format. This version corresponds to the balanced train, dev, and test splits of Rahimi et al. (2019), which supports 176 of the 282 languages from the original WikiANN corpus. Supported Tasks and Leaderboards

## q02 | doc 2 | ai4privacy/pii-masking-openpii-1m
Title: OpenPII 1M — Multilingual PII Masking Dataset (19 Labels, 23 Languages)
tasks: token-classification, text-generation; languages: English, Spanish, French, German, Portuguese, Italian, Dutch, Polish, Czech, Finnish, Greek, Swedish, Romanian, Danish, Hungarian, Bulgarian, Slovak, Lithuanian, Slovenian, Estonian, Croatian, Serbian, Latvian; modalities: text; license: other
OpenPII 1M — Multilingual PII Masking Dataset Overview The OpenPII 1M dataset is a large-scale, multilingual collection of 1,428,143 synthetic text examples with fine-grained PII (Personally Identifiable Information) annotations, spanning 23 European languages and 19 entity types. Built to advance open research in privacy-preserving NLP, this dataset enables the development and benchmarking of Named Entity Recognition (NER) models, token classification

## q02 | doc 3 | Babelscape/wikineural
Title: wikineural-dataset
tasks: token-classification; languages: English, Spanish, French, German, Portuguese, Russian, Italian, Dutch, Polish; modalities: text; license: cc-by-nc-sa-4.0
Dataset Card for WikiNEuRal dataset Description Summary: In a nutshell, WikiNEuRal consists in a novel technique which builds upon a multilingual lexical knowledge base (i.e., BabelNet) and transformer-based architectures (i.e., BERT) to produce high-quality annotations for multilingual NER. It shows consistent improvements of up to 6 span-based F1-score points against state-of-the-art alternative data production methods on common benchmarks for NER. We used this

## q02 | doc 4 | cyanic-selkie/wikianc
Title: WikiAnc
tasks: token-classification; languages: English, Chinese, Spanish, French, German, Portuguese, Japanese, Arabic, Russian, Hindi, Italian, Korean, Vietnamese, Dutch, Indonesian, Turkish, Bengali, Polish, Thai, Tamil, Czech, Finnish, Telugu, Greek, Swedish, Persian, Romanian, Marathi, Ukrainian, Danish, Urdu, Hungarian, Hebrew, Malayalam, Bulgarian, Slovak, Catalan, Swahili, Lithuanian, Gujarati, and 269 more; modalities: tabular, text; license: cc-by-sa-4.0
Dataset Card for WikiAnc Dataset Summary The WikiAnc dataset is an automatically generated dataset from Wikipedia (all languages) and Wikidata dumps (August, 2023). The code for generating the dataset can be found here. Supported Tasks wikificiation: The dataset can be used to train a model for Wikification. named-entity-linking: The dataset can be used to train a model for Named Entity Linking. Languages The text in the dataset is

## q02 | doc 5 | d0rj/SNeG-data-1.0
Title: SNeG-data-1.0
tasks: text-generation; languages: English, German, Russian, Kazakh, Belarusian, Uzbek, Kirghiz, Tatar, Bashkir, Yakut, Eastern Mari, Erzya, Chuvash, Moksha, Tuvinian, Western Mari, Kabardian, Udmurt, Russia Buriat, Kalmyk, Karachay-Balkar, Lezghian, Veps, Southern Altai, Chechen, Komi-Permyak, Livvi, Khakas, Komi-Zyrian, Karelian, Nogai, Khanty, Kumyk, Mansi, Ludian, Northern Altai; modalities: tabular, text; license: odc-by
SNeG-data-1.0 English · Русский SNeG-data-1.0 is a multilingual collection of news articles, literature, folklore, educational and reference materials, and other texts in languages of the CIS and the wider post-Soviet region, with an emphasis on low-resource languages. Statistics Both subsets contain a single shuffled train split. unfiltered contains the collected texts before cleaning; filtered contains the cleaned and deduplicated texts. Subset Records

## q02 | doc 6 | MultiCoNER/multiconer_v2
Title: multiconer_v2
tasks: token-classification; languages: English, Chinese, Spanish, French, German, Portuguese, Hindi, Italian, Bengali, Swedish, Persian, Ukrainian; license: cc-by-4.0
Complex named entities (NE), like the titles of creative works, are not simple nouns and pose challenges for NER systems (Ashwini and Choi, 2014). They can take the form of any linguistic constituent, like an imperative clause (“Dial M for Murder”), and do not look like traditional NEs (Persons, Locations, etc.). This syntactic ambiguity makes it challenging to recognize them based on context. We organized the MultiCoNER task (Malmasi et al., 2022) at SemEval-2022 to address these challenges in 11 languages, receiving a very positive community response with 34 system papers. Results confirmed the challenges of processing complex and long-tail NEs: even the largest pre-trained Transformers did not achieve top performance without external knowledge. The top systems infused transformers with ...

## q02 | doc 7 | bltlab/open-ner-core-types
Title: OpenNER 1.0: Standardized Open-Access Named Entity Recognition Datasets in 50+ Languages
tasks: token-classification; languages: English, Chinese, Spanish, German, Portuguese, Japanese, Arabic, Hindi, Italian, Dutch, Thai, Finnish, Greek, Swedish, Romanian, Marathi, Danish, Hebrew, Slovak, Catalan, Swahili, Slovenian, Croatian, Basque, Kazakh, Nepali, Amharic, Hausa, Yoruba, Galician, Igbo, Norwegian, Kinyarwanda, Zulu, Xhosa, Shona, Twi, Wolof, Tswana, Chichewa, and 2 more; modalities: text; license: cc-by-4.0
Dataset Card for OpenNER 1.0 OpenNER 1.0 is a standardized collection of openly-available named entity recognition (NER) datasets. OpenNER contains 36 NER corpora that span 52 languages, human-annotated in varying named entity ontologies. We correct annotation format issues, standardize the original datasets into a uniform representation with consistent entity type names across corpora, and provide the collection in a structure that enables research in multilingual and

# q05: preference pairs chosen rejected for DPO alignment
Narrative: Pairs or rankings of model responses with human or AI preference labels usable for RLHF, DPO or reward modeling. Plain instruction tuning data without preferences is not relevant.
Documents to judge: 3

## q05 | doc 1 | allenai/Dolci-DPO-Model-Response-Pool
Title: Dolci DPO Model Response Pool
languages: English; modalities: text; license: odc-by
Dolci DPO Model Response Pool This dataset contains up to 2.5 million responses for each model in the Olmo 3 DPO model pool, totalling about 71 million prompt, response pairs. Prompts are sourced from allenai/Dolci-Instruct-SFT, with additional data from allenai/WildChat. Dataset Structure Configurations Each model has its own configuration. Load a specific model's responses with: from datasets import load_dataset # Load a single model's responses

## q05 | doc 2 | Yang-Zhou/DAPO-Math-17k-Qwen3-235B-A22B-Thinking-2507-rejection-distill
Title: DAPO-Math-17k-Qwen3-235B-A22B-Thinking-2507-rejection-distill
tasks: text-generation; languages: English; license: apache-2.0
DAPO-Math-17k-Qwen3-235B-A22B-Thinking-2507-rejection-distill A high-quality Chain-of-Thought (CoT) dataset generated using Qwen/Qwen3-235B-A22B-Thinking-2507 with rejection sampling on BytedTsinghua-SIA/DAPO-Math-17k. This dataset is ideal for SFT distillation training to improve mathematical reasoning capabilities of models. The dataset format is compatible with LLaMA-Factory for efficient SFT training. Files dapo_distill_boxed.json: Single sampling subset (15

## q05 | doc 3 | allenai/tulu-3-sft-olmo-2-mixture-0225
Title: tulu-3-sft-olmo-2-mixture-0225
modalities: text
Used to train OLMo 2 32B. From the blog post: Filtered out instructions from the SFT dataset and the chosen responses of the preference data that included mentions of a date cutoff from the synthetic data generation process. This resulted in a new version of the instruction dataset, Tulu 3 SFT Mixture 0225, and preference dataset, OLMo-2-32B-pref-mix-0325. We use majority voting to improve the quality of answers to our synthetic math questions. For our Persona MATH and Grade School Math

# q08: speech recognition audio for low-resource African languages
Narrative: Transcribed speech for ASR covering African languages (Swahili, Yoruba, Hausa, Amharic, etc.). Large multilingual speech corpora that include several African languages are relevant; English-only ASR is not.
Documents to judge: 13

## q08 | doc 1 | reesjon9/Latin-Audio
Title: Vox Classica
tasks: text-to-speech, automatic-speech-recognition; languages: Latin; modalities: audio, text; license: cc-by-4.0
Dataset Summary Vox Classica is a Latin speech corpus of ~73 hours of audio, segmented into short audio clips by sentence. Vox Classica is a large-scale, ML-ready dataset of human-read Classical Latin. It was designed to address the absence of a publicly available human-read Latin corpus large enough for model training. Alignment and curation: Kaiyuan Zhao Language: Latin (Classical) Uses This dataset is built for training and evaluating speech processing models

## q08 | doc 2 | anonlion1/blue-tiger-stone-coffee-42
Title: ASR Aggregated Datasets v2
tasks: automatic-speech-recognition; languages: English, Spanish, French, German, Portuguese, Japanese, Italian, Swahili, Amharic, Yue Chinese, Hausa, Yoruba, Afrikaans, Igbo, Egyptian Arabic, Kinyarwanda, Zulu, Pedi, Xhosa, Kabyle, Ganda, Moroccan Arabic, Shona, Somali, Twi, Wolof, Lingala, Luo, Tigrinya, Standard Arabic, Fon, Nigerian Pidgin, Kabiyè, Mandarin Chinese, Dyula, Tswana, Chichewa, Plateau Malagasy, Ewe, Southern Sotho, and 295 more; license: other
ASR Aggregated Datasets v2 The cleaned v2 corpus of African-language speech-recognition data: 665 datasets, 336 languages (ISO 639-3), 17,950,840 utterances, 2.38 TB. Audio is 16 kHz mono FLAC inside Arrow. Each source dataset is its own DatasetDict, exactly as written by datasets.save_to_disk. Layout {group}__{iso639_3}[__{variant}]__{type}/ train/ validation/ test/ data-*.arrow, state.json, dataset_info.json DATASET_CARD.md dataset_dict.json

## q08 | doc 3 | multilingual-tts/open-bible
Title: OpenBibleTTS
tasks: text-to-speech, automatic-speech-recognition; languages: Central Kurdish, Hindi, Bengali, Marathi, Turkish, Vietnamese, Telugu, Tamil, Urdu, Malayalam, Kannada, Swahili, Yoruba, Gujarati, Luo, Standard Arabic, Panjabi, Hausa, Igbo, Shona, Assamese, Ganda, Chichewa, Haitian, Chhattisgarhi, Lingala, Twi, Ewe, Kikuyu, Nepali, Hiligaynon, North Ndebele, Oromo, Dawro, Gamo, Gofa; modalities: audio, text; license: cc-by-sa-4.0
OpenBibleTTS OpenBibleTTS is a large-scale, multilingual speech corpus for low-resource text-to-speech (TTS), spanning 37 underrepresented languages across five regions. It contains ~3,469 hours of aligned, verse-level read speech and 1,121,956 utterances, derived from the Open Bible platform and released under a permissive license. Alignment pipeline: https://github.com/davidguzmanr/open-bible-resources Source: Open Bible (CC BY-SA) Languages Africa (19), South

## q08 | doc 4 | anyantudre/MooreSpeechCorpora
Title: MooreSpeechCorpora
tasks: automatic-speech-recognition, text-to-speech, translation; languages: French, Mossi; modalities: audio, text; license: other
MooreSpeechCorpora Publicly available Mooré speech, aligned with its text, for speech recognition and text-to-speech. MooreSpeechCorpora collects publicly available Mooré (ISO 639-3 mos) speech, cut into sentences and paired with its text. This first version joins our three earlier datasets of read tales, riddles and proverbs, and adds the Mooré Bible from bible.com. It was built with FasoSpeechCorpora, which now also covers Dioula, Fulfuldé and Gourmantchéma. For

## q08 | doc 5 | AfriSpeech/open-bible-speech-african
Title: Open Bible Resources — African Languages
tasks: automatic-speech-recognition, text-to-speech; languages: Swahili, Hausa, Yoruba, Igbo, Ganda, Shona, Twi, Lingala, Luo, Chichewa, Ewe, Oromo, Kikuyu, Dawro, Gamo, Gofa, North Ndebele, Matengo; modalities: audio, text; license: cc-by-sa-4.0
Open Bible Resources — African Languages Spoken-audio Bible recordings aligned to verse-level text for 19 African languages — roughly 1,741 hours of audio across ~552,907 audio–text pairs (~357 GB). This dataset is the African-language subset of davidguzmanr/open-bible-resources, re-hosted here by AfriSpeech to make the African languages easy to find and use on their own. The audio and text are unchanged from the source; only the non-African configurations have been removed. All

## q08 | doc 6 | AfriSpeech/african-speech-public_v1
Title: african-speech-public_v1
modalities: audio, text
Languages Subset Language ISO 639-3 Region Clips Hours Train/Val/Test abbey_aba Abbey aba CI 1776 5.03 1574/166/36 ahanta_aha Ahanta aha GH 6908 20.30 6038/441/429 aja_ajg Aja ajg BJ 1942 5.71 1765/105/72 amharic_amh Amharic amh ET 11415 33.59 10340/603/472 atti_ati Attié ati CI 482 1.40 477/5/0 baoule_bci Baoule bci CI 2657 8.08 2307/125/225 bassa_cameroon_bas Bassa (Cameroon) bas CM 16269 48.58 14981/620/668 bassa_liberia_bsq Bassa (Liberia) bsq LR

## q08 | doc 7 | google/WaxalNLP
Title: Waxal NLP Datasets
tasks: automatic-speech-recognition, text-to-speech; languages: Yoruba, Amharic, Luo, Hausa, Nigerian Pidgin, Igbo, Shona, Ganda, Lingala, Dagbani, Twi, Ewe, Kikuyu, Tigrinya, Fanti, Swahili, Southern Dagaare, Malagasy, Akan, Nyankole, Acoli, Oromo, Masai, Sidamo, Wolaytta, Fulah, Ikposo, Bada, Sogdian; modalities: audio, text; license: cc-by-sa-4.0
Waxal Datasets The WAXAL dataset is a large-scale multilingual speech corpus for African languages, introduced in the paper WAXAL: A Large-Scale Multilingual African Language Speech Corpus. Dataset Description The Waxal project provides datasets for both Automated Speech Recognition (ASR) and Text-to-Speech (TTS) for African languages. The goal of this dataset's creation and release is to facilitate research that improves the accuracy and fluency of speech and

## q08 | doc 8 | neh7777/Pretraining-V1
Title: Pretraining-V1
tasks: text-to-speech, automatic-speech-recognition; languages: English, Spanish, French, German, Portuguese, Arabic, Russian, Hindi, Italian, Dutch, Turkish, Bengali, Polish, Tamil, Telugu, Marathi, Urdu, Malayalam, Gujarati, Kannada, Panjabi, Assamese, Nepali, Oriya, Sanskrit, Maithili, Uighur, Dogri, Konkani; modalities: audio, text; license: cc-by-4.0
Indic TTS Unified v1 A large-scale, unified collection of speech data for text-to-speech (TTS) and speech research. This dataset consolidates 17 distinct source datasets into a single, schema-normalized resource covering Indian / South Asian languages, plus major European, African, MENA, and Central Asian languages, with over 13.7 million utterances and 26,000+ hours of audio. All audio is resampled to 24 kHz mono. Every row follows an identical schema regardless of source

## q08 | doc 9 | intronhealth/AfriSwitch
Title: AfriSwitch
tasks: automatic-speech-recognition; languages: English, French, Swahili, Amharic, Hausa, Yoruba, Afrikaans, Igbo, Kinyarwanda, Zulu, Ganda, Shona, Nigerian Pidgin, Tswana, Oromo; modalities: audio, text; license: cc-by-nc-sa-4.0
AfriSwitch: In-the-Wild African Code-Switched Speech Benchmark Dataset Description AfriSwitch is a 54.41-hour, human-transcribed test benchmark of in-the-wild, conversational code-switched speech spanning 14 African languages: Amharic, Pidgin, Kinyarwanda, Yoruba, Hausa, Oromo, Igbo, Zulu, French, Shona, Swahili, Tswana, Luganda, Afrikaans, each switching with English. This release is distributed as a single test split (evaluation-only benchmark). License: CC BY

## q08 | doc 10 | ghanaopenai/navigation-corpus-speech-full-dagbani
Title: Ghana TTS Navigation Corpus (Dagbani)
tasks: text-to-speech, automatic-speech-recognition; languages: English, Dagbani; modalities: audio, text; license: cc-by-nc-4.0
This dataset is shared under CC BY-NC 4.0, which means you are free to use, share, and adapt it for non-commercial research and educational purposes with attribution. You can read the full license at https://creativecommons.org/licenses/by-nc/4.0/. Ghana TTS Navigation Corpus — Dagbani Synthetic speech dataset for navigation. Structure audio/ – all .wav audio files text/ – matching .txt files with transcriptions metadata.csv – full metadata table

## q08 | doc 11 | ghanaopenai/ghana-speech-ipa
Title: Ghana Speech — Audio with IPA Transcripts
tasks: text-to-speech, automatic-speech-recognition; languages: Hausa, Twi, Ewe, Dagbani, Fanti, Akan; modalities: audio, text; license: cc-by-4.0
Ghana Speech — Audio with IPA Transcripts Speech with both transcript forms: the original orthography and the IPA phoneme sequence read off the audio by ASR. Each language is a subset, with real train/validation splits. from datasets import load_dataset ds = load_dataset("ghanaopendata/ghana-speech-ipa", "Akuapem_Twi_twi", split="train") ds[0]["audio"] # decoded waveform, 16 kHz ds[0]["text"] # original orthography ds[0]["ipa"] # IPA phonemes 369,347 clips · ~747 h

## q08 | doc 12 | vdivyasharma/IndicSynth
Title: IndicSynth
tasks: audio-classification, text-to-speech, automatic-speech-recognition; languages: Hindi, Bengali, Tamil, Telugu, Marathi, Urdu, Malayalam, Gujarati, Kannada, Panjabi, Oriya, Sanskrit; modalities: audio, text; license: cc-by-nc-4.0
IndicSynth: Indian Multilingual Audio Deepfake Detection & Anti-Spoofing Dataset A Large-Scale Multilingual Synthetic Speech Dataset for Low-Resource Indian Languages to facilitate audio deepfake detection and anti-spoofing research 🏆 Outstanding Paper Award, ACL 2025 🧠 Overview IndicSynth is a novel multilingual synthetic speech dataset designed to advance multilingual audio deepfake detection (ADD) and anti-spoofing research. It covers 12 low-resource Indian

## q08 | doc 13 | Phsntom/WaxalNLP
Title: Waxal NLP Datasets
tasks: automatic-speech-recognition, text-to-speech; languages: Yoruba, Amharic, Luo, Hausa, Igbo, Shona, Ganda, Lingala, Dagbani, Twi, Ewe, Kikuyu, Tigrinya, Fanti, Swahili, Southern Dagaare, Malagasy, Akan, Nyankole, Acoli, Oromo, Masai, Sidamo, Wolaytta, Fulah, Ikposo, Sogdian; modalities: audio, text; license: cc-by-sa-4.0
Waxal Datasets Dataset Description The Waxal project provides datasets for both Automated Speech Recognition (ASR) and Text-to-Speech (TTS) for African languages. The goal of this dataset's creation and release is to facilitate research that improves the accuracy and fluency of speech and language technology for these underserved languages, and to serve as a repository for digital preservation. The Waxal datasets are collections acquired through partnerships with

# q10: python code generation benchmark with unit tests
Narrative: Programming problems where generated Python code is checked by test cases (HumanEval or MBPP style). Code corpora without tests are partially relevant.
Documents to judge: 2

## q10 | doc 1 | md-nishat-008/mHumanEval-Benchmark
Title: mHumanEval-Benchmark
languages: English, Chinese, Spanish, French, German, Portuguese, Japanese, Arabic, Russian, Hindi, Italian, Korean, Vietnamese, Dutch, Indonesian, Turkish, Bengali, Polish, Thai, Tamil, Czech, Finnish, Telugu, Greek, Swedish, Persian, Romanian, Marathi, Ukrainian, Danish, Urdu, Hungarian, Hebrew, Malayalam, Bulgarian, Slovak, Catalan, Swahili, Lithuanian, Gujarati, and 144 more; modalities: text; license: apache-2.0
🔷 Accepted in NAACL Proceedings (2025) 🔷 mHumanEval The mHumanEval benchmark is curated based on prompts from the original HumanEval 📚 [Chen et al., 2021]. It includes a total of 33,456 prompts for Python, and 836,400 in total - significantly expanding from the original 164.

## q10 | doc 2 | TencentARC/Plot2Code
Title: Plot2Code
tasks: text-generation, text-to-image, image-to-text, image-to-image; languages: English; modalities: image, text; license: apache-2.0
Plot2Code Benchmark Plot2Code benchmark is now open-sourced at huggingface (ARC Lab) and GitHub. More information can be found in our paper. Why we need Plot2Code? 🧐 While MLLMs have demonstrated potential in visual contexts, their capabilities in visual coding tasks have not been thoroughly evaluated. Plot2Code offers a platform for comprehensive assessment of these models. 🤗 To enable individuals to ascertain the proficiency of AI assistants in generating

# q11: instruction tuning conversations with apache or mit license
Narrative: Instruction following or chat fine-tuning data released under a permissive license (apache-2.0, mit, cc-by). Instruction data with non-commercial or unknown license is partially relevant.
Documents to judge: 5

## q11 | doc 1 | ai4bharat/IndicIFEval
Title: IndicIFEval
tasks: text-generation; languages: English, Hindi, Bengali, Tamil, Telugu, Marathi, Urdu, Malayalam, Gujarati, Kannada, Panjabi, Assamese, Nepali, Oriya, Sanskrit; modalities: text; license: cc-by-4.0
IndicIFEval Paper | GitHub Instruction-following benchmarks remain predominantly English-centric, leaving a critical evaluation gap for the hundreds of millions of Indic language speakers. We introduce IndicIFEval, a benchmark evaluating constrained generation of LLMs across 14 Indic languages using automatically verifiable, rule-based instructions. It combines two complementary tracks: IndicIFEval-Trans, translated prompts from IFEval carefully localized for Indic

## q11 | doc 2 | adventists-ai/sophon-realtime-4b-compare
Title: Sophon-Realtime-4B vs Haru-4B, PersonaPlex-7B and Moshi (same-pipeline comparison)
languages: English, Chinese, Spanish, French, German, Portuguese, Japanese, Russian, Italian, Korean; modalities: audio, text; license: apache-2.0
Sophon-Realtime-4B vs Haru-4B, PersonaPlex-7B and Moshi: same questions, same pipeline, same judge Everything behind the comparison in our write-up (中文): protocol, model settings, scripts, and every model's answer to every question with its score. Rerun it, or check any single item. The same spoken question to all four models, in 75 seconds. Results (English, spoken questions in, spoken answers out) Sophon-Realtime-4B Haru-4B PersonaPlex-7B Moshi-7B

## q11 | doc 3 | Arko007/zenyx-instruct-exact
Title: Zenyx Instruct Exact: Rule-Based Exact-Instruction Chat Data
tasks: text-generation; languages: English; modalities: text; license: apache-2.0
Zenyx Instruct Exact About 250 Million Rule-Based Exact-Instruction Rows in 33 Categories Every Answer Computed by Code • Code Answers Executed • Think-Style, Multi-Turn • Apache-2.0 🧭 The Zenyx Dataset Family: Which Dataset Should You Use? Every Zenyx dataset lives under Arko007 and follows one convention: a messages column holding a JSON string of chat turns (roles system, user, assistant, tool), optional tools, and a src tag naming the family. The

## q11 | doc 4 | Jackrong/GLM-5.1-Reasoning-1M-Cleaned
Title: GLM-5.1-Reasoning-1M-Cleaned
tasks: text-generation, question-answering; languages: English, Chinese; modalities: text; license: apache-2.0
GLM-5.1-Reasoning-1M-Cleaned GLM-5.1-Reasoning-1M-Cleaned is a cleaned and reformatted derivative of Kassadin88/GLM-5.1-1000000x. It preserves the original four-subset layout (main, PHD-Science, Multilingual-STEM, Math) while converting every example into a unified SFT-ready schema with explicit conversations, input, output, domain, and meta fields. This release was prepared from the original dataset published by Kassadin88. Summary Teacher model in the data:

## q11 | doc 5 | akoksal/muri-it-language-split
Title: Multiling
tasks: text-generation, question-answering, summarization; languages: English, French, code, German, Spanish, Cebuano, Hindi, Italian, Dutch, Portuguese, Danish, Finnish, Russian, Polish, Thai, Bengali, Maithili, Marathi, Pedi, Japanese, Turkish, Vietnamese, Czech, Swedish, Telugu, Romanian, Hungarian, Korean, Modern Greek, Iloko, Tamil, Urdu, Bulgarian, Ligurian, Lithuanian, Malayalam, Ukrainian, Kannada, Crimean Tatar, Filipino, and 161 more; modalities: text; license: apache-2.0
MURI-IT: Multilingual Instruction Tuning Dataset for 200 Languages via Multilingual Reverse Instructions MURI-IT is a large-scale multilingual instruction tuning dataset containing 2.2 million instruction-output pairs across 200 languages. It is designed to address the challenges of instruction tuning in low-resource languages with Multilingual Reverse Instructions (MURI), which ensures that the output is human-written, high-quality, and authentic to the cultural and linguistic

# q16: function calling and tool use conversations for agents
Narrative: Dialogues or examples where a model calls tools, APIs or functions (with schemas and calls). General agent benchmarks without tool calls are partially relevant.
Documents to judge: 2

## q16 | doc 1 | Rcarvalo/tool-calling-s2s-v3
Title: Tool calling S2S v3 — dialogues d'accueil parlés avec appels d'outils (FR + EN)
tasks: audio-to-audio; languages: English, French; modalities: audio, text; license: cc-by-4.0
Tool calling S2S v3 — 3 094 dialogues d'accueil parlés, avec les quatre outils Dialogues entre un visiteur et Alex, l'assistante vocale d'accueil de Sia, qui décide d'appeler un outil (find_employee, notify_employee_via_teams, call_backup_staff, get_company_info), lit son résultat et répond à voix haute. Format d'entraînement parole à parole de LFM2.5-Audio : tour de décision en texte seul, appel au protocole LFM2 (<|tool_call_start|>…), résultat d'outil, puis réplique parlée.

## q16 | doc 2 | armand0e/teich-test-v1
Title: hy3-preview coding agent traces
modalities: tabular, text
hy3-preview coding agent traces This directory contains raw agent trace files generated by teich. All assistant responses were generated by tencent/hy3-preview:free. Training-ready tools Use this tools payload when rendering converted examples through your training chat template. The same structure is emitted on each converted example as the tools field. [ { "type": "function", "function": { "name": "bash", "description": "Execute bash

# q18: parallel sentences for machine translation between English and many languages
Narrative: Aligned sentence pairs for translation covering many language pairs with English. Single-pair corpora are partially relevant; monolingual multilingual text is not relevant.
Documents to judge: 16

## q18 | doc 1 | ai4bharat/IN22-Gen
Title: in22-gen
tasks: translation; languages: English, Hindi, Bengali, Tamil, Telugu, Marathi, Urdu, Malayalam, Gujarati, Kannada, Panjabi, Assamese, Nepali, Oriya, Sanskrit, Santali, Maithili, Sindhi, Manipuri, Kashmiri, Goan Konkani, Bodo, Dogri; modalities: text; license: cc-by-4.0
IN22-Gen IN22 is a newly created comprehensive benchmark for evaluating machine translation performance in multi-domain, n-way parallel contexts across 22 Indic languages. IN22-Gen is a general-purpose multi-domain evaluation subset of IN22. It has been created from two sources: Wikipedia and Web Sources offering diverse content spanning news, entertainment, culture, legal, and India-centric topics. The evaluation subset consists of 1024 sentences translated across 22 Indic

## q18 | doc 2 | severo/flores_101
Title: flores101
tasks: text-generation, translation; languages: English, Spanish, French, German, Portuguese, Japanese, Arabic, Russian, Hindi, Italian, Korean, Vietnamese, Dutch, Indonesian, Turkish, Bengali, Polish, Thai, Tamil, Czech, Finnish, Telugu, Greek, Swedish, Persian, Romanian, Marathi, Ukrainian, Danish, Urdu, Hungarian, Hebrew, Malayalam, Bulgarian, Slovak, Catalan, Swahili, Lithuanian, Gujarati, Slovenian, and 61 more; license: cc-by-sa-4.0
One of the biggest challenges hindering progress in low-resource and multilingual machine translation is the lack of good evaluation benchmarks. Current evaluation benchmarks either lack good coverage of low-resource languages, consider only restricted domains, or are low quality because they are constructed using semi-automatic procedures. In this work, we introduce the FLORES evaluation benchmark, consisting of 3001 sentences extracted from English Wikipedia and covering a variety of different topics and domains. These sentences have been translated in 101 languages by professional translators through a carefully controlled process. The resulting dataset enables better assessment of model quality on the long tail of low-resource languages, including the evaluation of many-to-many multilingual translation systems, as all translations are multilingually aligned. By publicly releasing ...

## q18 | doc 3 | sentence-transformers/parallel-sentences-talks
Title: Talks
tasks: feature-extraction, sentence-similarity; languages: English, Chinese, Spanish, French, German, Portuguese, Japanese, Arabic, Russian, Hindi, Italian, Korean, Vietnamese, Dutch, Indonesian, Turkish, Polish, Thai, Czech, Finnish, Greek, Swedish, Persian, Romanian, Marathi, Ukrainian, Danish, Urdu, Hungarian, Hebrew, Bulgarian, Slovak, Catalan, Lithuanian, Gujarati, Slovenian, Estonian, Croatian, Serbian, Latvian, and 11 more; modalities: text
Dataset Card for Parallel Sentences - Talks This dataset contains parallel sentences (i.e. English sentence + the same sentences in another language) for numerous other languages. Most of the sentences originate from the OPUS website. In particular, this dataset contains the Talks dataset. Related Datasets The following datasets are also a part of the Parallel Sentences collection: parallel-sentences-europarl parallel-sentences-global-voices

## q18 | doc 4 | apple/mkqa
Title: Multilingual Knowledge Questions and Answers
tasks: question-answering; languages: English, Chinese, Spanish, French, German, Portuguese, Japanese, Arabic, Russian, Italian, Korean, Vietnamese, Dutch, Turkish, Polish, Thai, Finnish, Swedish, Danish, Hungarian, Hebrew, Malay, Khmer, Norwegian; license: cc-by-3.0
We introduce MKQA, an open-domain question answering evaluation set comprising 10k question-answer pairs sampled from the Google Natural Questions dataset, aligned across 26 typologically diverse languages (260k question-answer pairs in total). For each query we collected new passage-independent answers. These queries and answers were then human translated into 25 Non-English languages.

## q18 | doc 5 | mimir-lcm/fineweb-2-sentence-split
Title: fineweb-2-sentence-split
languages: Chinese, Spanish, French, German, Portuguese, Japanese, Arabic, Russian, Hindi, Italian, Korean, Vietnamese, Dutch, Indonesian, Turkish, Bengali, Polish, Thai, Tamil, Czech, Telugu, Swedish, Romanian, Marathi, Ukrainian, Danish, Urdu, Hebrew, Malayalam, Bulgarian, Slovak, Catalan, Swahili, Slovenian, Croatian, Kannada, Serbian, Latvian, Nepali, Macedonian, and 4 more; modalities: text; license: odc-by
Fineweb 2 split into sentences. Instances per languages were sampled by us to balance the data w.r.t. Fineweb-edu. To split the text into sentences we used the sat3-l model from the wtpsplit library. We fix a sentence threshold of 0.02 and a maximum sentence length of 256. If you use this dataset, you should cite: @misc{penedo2025fineweb2pipelinescale, title={FineWeb2: One Pipeline to Scale Them All -- Adapting Pre-Training Data Processing to Every Language}, author={Guilherme Penedo and

## q18 | doc 6 | SevenAIGmbH/tatoeba_mt_parquet
Title: The Tatoeba Translation Challenge
tasks: text-generation, translation; languages: English, Chinese, Spanish, French, German, Portuguese, Japanese, Arabic, Russian, Hindi, Italian, Korean, Vietnamese, Dutch, Indonesian, Turkish, Bengali, Polish, Thai, Tamil, Czech, Finnish, Telugu, Greek, Swedish, Persian, Romanian, Marathi, Ukrainian, Danish, Urdu, Hungarian, Hebrew, Malayalam, Bulgarian, Catalan, Swahili, Lithuanian, Slovenian, Estonian, and 53 more; modalities: text; license: cc-by-2.0
Dataset Card for DigitalLearningGmbH/tatoeba_mt_parquet This is a mirror of Helsinki-NLP/tatoeba_mt, converted to parquet for compatibility with newer huggingface requirements. Original dataset card follows. Dataset Summary The Tatoeba Translation Challenge is a multilingual data set of machine translation benchmarks derived from user-contributed translations collected by Tatoeba.org and provided as parallel corpus from OPUS. This dataset includes test and

## q18 | doc 7 | Helsinki-NLP/europarl
Title: OPUS Europarl (European Parliament Proceedings Parallel Corpus)
tasks: translation; languages: English, Spanish, French, German, Portuguese, Italian, Dutch, Polish, Czech, Finnish, Greek, Swedish, Romanian, Danish, Hungarian, Bulgarian, Slovak, Lithuanian, Slovenian, Estonian, Latvian; modalities: text; license: unknown
Dataset Card for OPUS Europarl (European Parliament Proceedings Parallel Corpus) Dataset Summary A parallel corpus extracted from the European Parliament web site by Philipp Koehn (University of Edinburgh). The main intended use is to aid statistical machine translation research. More information can be found at http://www.statmt.org/europarl/ Supported Tasks and Leaderboards Tasks: Machine Translation, Cross Lingual Word Embeddings (CWLE) Alignment

## q18 | doc 8 | shareAI/ShareGPT-Chinese-English-90k
Title: ShareGPT-Chinese-English-90k
tasks: question-answering, text-generation; languages: English, Chinese; license: apache-2.0
ShareGPT-Chinese-English-90k Bilingual Human-Machine QA Dataset A high-quality Chinese-English parallel bilingual human-machine QA dataset, covering user questions in real and complex scenarios. It is used for training high-quality dialogue models (more robust in instruction distribution than those datasets generated by repeatedly calling API interfaces to simulate machine-generated Q&A, like Moss) Features: Provides fully semantically equivalent Chinese-English parallel

## q18 | doc 9 | qvac/TranslatePsy-AfriSLM-Synthetic-Mix
Title: TranslatePsy-AfriSLM-Synthetic-Mix
tasks: translation, text-generation; languages: English, Swahili, Amharic, Hausa, Yoruba, Afrikaans, Igbo, Kinyarwanda, Zulu, Xhosa, Ganda, Shona, Somali, Wolof, Lingala, Tswana, Chichewa, Southern Sotho, Malagasy, Oromo; modalities: text; license: cc-by-nc-4.0
TranslatePsy-AfriSLM Synthetic Mix TranslatePsy-AfriSLM Synthetic Mix is a quality-filtered synthetic parallel corpus for machine translation between English and 19 Sub-Saharan African languages. It contains 215,653,192 bidirectional training examples and was selected as the primary African translation component used to post-train the TranslatePsy-AfriSLM model family. The dataset accompanies the EMNLP 2026 paper TranslatePsy-AfriSLM: High-Quality Data Scaling For Low-Resource

## q18 | doc 10 | sentence-transformers/parallel-sentences-wikimatrix
Title: WikiMatrix
tasks: feature-extraction, sentence-similarity; languages: English, Chinese, Spanish, French, German, Portuguese, Japanese, Arabic, Russian, Hindi, Italian, Korean, Vietnamese, Dutch, Indonesian, Polish, Czech, Finnish, Greek, Persian, Romanian, Marathi, Ukrainian, Danish, Hebrew, Bulgarian, Slovak, Catalan, Lithuanian, Slovenian, Estonian, Croatian, Serbian, multilingual, Macedonian, Galician, Georgian, Albanian; modalities: text
Dataset Card for Parallel Sentences - WikiMatrix This dataset contains parallel sentences (i.e. English sentence + the same sentences in another language) for numerous other languages. Most of the sentences originate from the OPUS website. In particular, this dataset contains the WikiMatrix dataset. Related Datasets The following datasets are also a part of the Parallel Sentences collection: parallel-sentences-europarl parallel-sentences-global-voices

## q18 | doc 11 | HuggingFaceFW/finetranslations
Title: FineTranslations
tasks: text-generation, translation; languages: French, Yue Chinese, German, Spanish, Central Kurdish, Cebuano, Hindi, Italian, Dutch, Egyptian Arabic, Portuguese, Danish, Finnish, Russian, Santali, Asturian, Polish, Thai, Bengali, Maithili, Marathi, Japanese, Turkish, Vietnamese, Czech, Swedish, Telugu, Kabyle, Romanian, Hungarian, Indonesian, Korean, Manipuri, Modern Greek, Iloko, Tamil, Urdu, Bulgarian, Lithuanian, Malayalam, and 457 more; modalities: tabular, text; license: odc-by
💬 FineTranslations The world's knowledge in 1+1T tokens of parallel text What is it? This dataset contains over 1 trillion tokens of parallel text in English and 500+ languages. It was obtained by translating data from 🥂 FineWeb2 into English using Gemma3 27B. We relied on datatrove's inference runner to deploy a synthetic data pipeline at scale. Its checkpointing and VLLM lifecycle management features allowed us to use leftover compute from the HF

## q18 | doc 12 | sentence-transformers/parallel-sentences-ccmatrix
Title: CCMatrix
tasks: feature-extraction, sentence-similarity; languages: Chinese, Spanish, French, German, Portuguese, Japanese, Arabic, Russian, Hindi, Italian, Korean, Vietnamese, Dutch, Indonesian, Turkish, Bengali, Polish, Tamil, Czech, Finnish, Greek, Swedish, Persian, Romanian, Marathi, Ukrainian, Danish, Urdu, Hungarian, Hebrew, Malayalam, Bulgarian, Slovak, Catalan, Swahili, Lithuanian, Slovenian, Estonian, Croatian, Serbian, and 35 more; modalities: text
Dataset Card for Parallel Sentences - CCMatrix This dataset contains parallel sentences (i.e. English sentence + the same sentences in another language) for numerous other languages. The texts originate from the CCMatrix dataset. Related Datasets The following datasets are also a part of the Parallel Sentences collection: parallel-sentences-europarl parallel-sentences-global-voices parallel-sentences-muse parallel-sentences-jw300

## q18 | doc 13 | sentence-transformers/parallel-sentences-tatoeba
Title: Tatoeba
tasks: feature-extraction, sentence-similarity; languages: English, Chinese, Spanish, French, German, Portuguese, Japanese, Arabic, Russian, Hindi, Italian, Korean, Vietnamese, Dutch, Indonesian, Turkish, Polish, Thai, Czech, Finnish, Greek, Swedish, Persian, Romanian, Marathi, Ukrainian, Danish, Urdu, Hungarian, Hebrew, Bulgarian, Slovak, Catalan, Lithuanian, Gujarati, Slovenian, Estonian, Serbian, Latvian, multilingual, and 10 more; modalities: text
Dataset Card for Parallel Sentences - Tatoeba This dataset contains parallel sentences (i.e. English sentence + the same sentences in another language) for numerous other languages. Most of the sentences originate from the OPUS website. In particular, this dataset contains the Tatoeba dataset. Related Datasets The following datasets are also a part of the Parallel Sentences collection: parallel-sentences-europarl parallel-sentences-global-voices

## q18 | doc 14 | mrlbenchmarks/global-piqa-parallel
Title: Global PIQA Parallel
tasks: question-answering, multiple-choice; languages: English, Chinese, Spanish, French, German, Portuguese, Japanese, Arabic, Russian, Hindi, Italian, Korean, Vietnamese, Dutch, Indonesian, Turkish, Bengali, Polish, Thai, Tamil, Czech, Finnish, Telugu, Greek, Swedish, Persian, Romanian, Marathi, Ukrainian, Danish, Urdu, Hungarian, Hebrew, Malayalam, Bulgarian, Slovak, Catalan, Swahili, Lithuanian, Gujarati, and 84 more; modalities: image, tabular, text; license: cc-by-sa-4.0
Global PIQA Parallel Global PIQA is a participatory commonsense reasoning benchmark for over 100 languages, constructed by hand by over 350 researchers from over 65 countries around the world. The parallel split is a multi-parallel dataset for 131 language varieties, covering five continents, 16 language families, and 23 writing systems. In this parallel split, each example was machine-translated from English, then manually corrected by a native speaker of the target language.

## q18 | doc 15 | goaicorp/mos-fr-parallel-internal
Title: mos-fr-parallel-internal
tasks: translation; languages: French, Mossi; modalities: text; license: other
mos-fr-parallel-internal GO AI Corp's internal French-Mooré parallel corpus, for machine translation. [!CAUTION] GO AI Corp internal data, not for sharing. Access is given only under a written agreement with GO AI Corp (research collaboration or commercial licence). Looking for open French-Mooré text? Request access to anyantudre/MooreFrenchParallel instead, for non-commercial research only. Résumé en français. Corpus interne de textes parallèles français-mooré de GO AI Corp, pour

## q18 | doc 16 | esdurmus/wiki_lingua
Title: WikiLingua
tasks: summarization; languages: English, Chinese, Spanish, French, German, Portuguese, Japanese, Arabic, Russian, Hindi, Italian, Korean, Vietnamese, Dutch, Indonesian, Turkish, Thai, Czech; modalities: text; license: cc-by-3.0
Dataset Card for "wiki_lingua" Dataset Summary We introduce WikiLingua, a large-scale, multilingual dataset for the evaluation of cross-lingual abstractive summarization systems. We extract article and summary pairs in 18 languages from WikiHow, a high quality, collaborative resource of how-to guides on a diverse set of topics written by human authors. We create gold-standard article-summary alignments across languages by aligning the images that are used to

# q19: emotion recognition from speech audio
Narrative: Audio recordings of speech labeled with emotions. Text emotion datasets are partially relevant; music datasets are not relevant.
Documents to judge: 3

## q19 | doc 1 | frabonzi/emotionplex-duplex-multispeaker
Title: Emotionplex duplex multispeaker
tasks: audio-to-audio; languages: English; modalities: audio, text; license: other
Emotionplex duplex multispeaker About 55 hours of English full-duplex conversations for finetuning PersonaPlex. Each clip is one user turn and one agent reply. Speech was synthesized with Boson AI Higgs Audio v3 TTS 4B (Higgs TTS 3). The agent was trained to follow: Answer with a {emotion} tone. where {emotion} is happy, sad, angry, or neutral. Speech time by emotion, from each turn's start and end. Padding and the gap between speakers are not included. The channels overlap, so

## q19 | doc 2 | iciclab/Robot_physics_interaction_with_Human_linguistic
Title: LMSM Physical Interaction, Speech, and Prosody Dataset
modalities: video, image
Physical Interaction, Speech, and Prosody Dataset This dataset supports the study of how spoken language and vocal prosody express human judgments during physical interaction. It brings together interaction videos, time-indexed image sequences, human speech, corresponding text, and task annotations within the Linguistically Mediated Sensorimotor Metacognition (LMSM) framework. The current release contains 998 human speech recordings contributed by 43 participants. The recordings

## q19 | doc 3 | basis-ai/basis-global-emotions
Title: Basis Global Emotions
tasks: text-to-speech, audio-classification; languages: English, Chinese, Spanish, French, German, Portuguese, Japanese, Arabic, Russian, Hindi, Italian, Korean, Vietnamese, Dutch, Indonesian, Turkish, Bengali, Polish, Thai, Tamil, Czech, Finnish, Telugu, Greek, Swedish, Romanian, Marathi, Ukrainian, Danish, Urdu, Hungarian, Hebrew, Malayalam, Bulgarian, Slovak, Swahili, Lithuanian, Gujarati, Slovenian, Estonian, and 43 more; modalities: audio, text; license: other
Basis Global Emotions Listen first: speech samples Overview 525.17 hours · 137,696 recordings · 54,575 series · 10,420 speakers · 108 locales Each recording is one native speaker performing a line in a described situation according to a steer, which is an emotion (e.g. happy, frustrated) or a direction (e.g., whispering, screaming). Recordings are organized into what we call series: the same speaker reads the same line multiple times to control for speaker

# q21: SQuAD style extractive reading comprehension
Narrative: Question answering where the answer is a span of a given passage (SQuAD and similar). Open domain or multiple choice QA is partially relevant.
Documents to judge: 1

## q21 | doc 1 | facebook/belebele
Title: Belebele
tasks: question-answering, zero-shot-classification, text-classification, multiple-choice; languages: English, Chinese, Spanish, French, German, Portuguese, Japanese, Arabic, Russian, Hindi, Italian, Korean, Vietnamese, Dutch, Indonesian, Turkish, Bengali, Polish, Thai, Tamil, Czech, Finnish, Telugu, Greek, Swedish, Persian, Romanian, Marathi, Ukrainian, Danish, Urdu, Hungarian, Hebrew, Malayalam, Bulgarian, Slovak, Catalan, Swahili, Lithuanian, Gujarati, and 56 more; modalities: text; license: cc-by-sa-4.0
The Belebele Benchmark for Massively Multilingual NLU Evaluation Belebele is a multiple-choice machine reading comprehension (MRC) dataset spanning 122 language variants. This dataset enables the evaluation of mono- and multi-lingual models in high-, medium-, and low-resource languages. Each question has four multiple-choice answers and is linked to a short passage from the FLORES-200 dataset. The human annotation procedure was carefully curated to create questions that

# q22: visual question answering on charts and documents
Narrative: Images of charts, plots, infographics or documents paired with questions and answers. Natural image VQA is partially relevant.
Documents to judge: 1

## q22 | doc 1 | ibm-granite/ChartNet
Title: ChartNet
tasks: image-to-text, visual-question-answering, table-question-answering, text-generation; languages: English, Chinese, Spanish, French, German, Portuguese, Japanese, Arabic, Italian, Korean, Dutch, Czech; modalities: image, text; license: cdla-permissive-2.0
ChartNet: A Million-Scale Multimodal Dataset for Chart Understanding 🌐 Homepage | 📖 arXiv 📰 Latest Update — October 2026 ChartNet introduces two new datasets: Multi-Panel Charts: Complex figures with multiple subplots, supporting structured data extraction and chart summarization. Multilingual Charts: Additional charts in 11 languages besides English, supporting multilingual chart understanding and data extraction. Languages include Arabic

# q23: court decisions and legal documents for NLP
Narrative: Legal texts (case law, contracts, statutes) prepared for NLP tasks such as classification, retrieval or QA. Non-legal government documents are not relevant.
Documents to judge: 2

## q23 | doc 1 | G4KMU/LEMUR
Title: EU Law Dataset - Category 15.10
tasks: text-retrieval; languages: English, Spanish, French, German, Portuguese, Italian, Dutch, Polish, Czech, Finnish, Greek, Swedish, Romanian, Hungarian, Bulgarian, Slovak, Lithuanian, Slovenian, Estonian, Croatian, Latvian, Irish, Maltese; modalities: document, tabular, text; license: mit
EU Law Dataset – Category 15.10: Environment This dataset contains official legal documents from the European Union, collected from the EUR-Lex website, specifically under category 15.10: "Environment". The documents span from the year 1961 to 2025 and are provided in multiple European "languages. The original documents are in PDF format and have been converted into various text-based formats using OLMCR. The dataset splits represent the different "languages available for each

## q23 | doc 2 | dennlinger/eur-lex-sum
Title: eur-lex-sum
tasks: translation, summarization; languages: English, Spanish, French, German, Portuguese, Italian, Dutch, Polish, Czech, Finnish, Greek, Swedish, Romanian, Danish, Hungarian, Bulgarian, Slovak, Lithuanian, Slovenian, Estonian, Croatian, Latvian, Irish, Maltese; license: cc-by-4.0
The EUR-Lex-Sum dataset is a multilingual resource intended for text summarization in the legal domain. It is based on human-written summaries of legal acts issued by the European Union. It distinguishes itself by introducing a smaller set of high-quality human-written samples, each of which have much longer references (and summaries!) than comparable datasets. Additionally, the underlying legal acts provide a challenging domain-specific application to legal texts, which are so far underrepresented in non-English languages. For each legal act, the sample can be available in up to 24 languages (the officially recognized languages in the European Union); the validation and test samples consist entirely of samples available in all languages, and are aligned across all languages at the paragraph level.

# q25: Chinese chat dialogues for fine-tuning assistants
Narrative: Conversational or instruction data in Chinese for training chat assistants. Multilingual chat data that includes Chinese is partially relevant.
Documents to judge: 3

## q25 | doc 1 | sensix-zo/zo-chats
Title: zo-chats
tasks: text-generation; languages: Lushai, Tedim Chin, Siyin Chin, Paite Chin, Thado Chin, Falam Chin, Hmar, Gangte, Vaiphei, Zou, Simte, Biete; modalities: text; license: other
Zo chats: question-and-answer conversations in Zo languages Chats for supervised fine-tuning (SFT), mostly Paite, with a little Mizo and Thadou. Built 11 November 2026 and corrected on 23 November 2026 (see below). This is the chats-only set. from datasets import load_dataset ds = load_dataset("sensix-zo/zo-chats", "all") # or "paite_pck", "mizo_lus", "thadou_tcz" ... Columns: messages (a list of role / content turns), lang, quality, source, turns (for multi-turn

## q25 | doc 2 | alibayram/magibu-melez-sft
Title: Magibu Melez SFT
tasks: text-generation, image-text-to-text; languages: English, Chinese, Spanish, French, German, Portuguese, Japanese, Arabic, Russian, Hindi, Italian, Korean, Vietnamese, Dutch, Indonesian, Turkish, Bengali, Polish, Thai, Tamil, Czech, Finnish, Telugu, Greek, Swedish, Persian, Romanian, Marathi, Ukrainian, Danish, Urdu, Hungarian, Hebrew, Bulgarian, Slovak, Swahili, Gujarati, Croatian, Panjabi, Serbian, and 10 more; modalities: text; license: cc-by-sa-4.0
Magibu Melez SFT Supervised fine-tuning data for Magibu Melez (developed by Magibu AI Lab): conversations with an explicit thinking trace on every assistant turn. 21,885 conversations in 9 configs; every config has a turkish and an english split, and kimlik (identity) also has a multilingual split. Every row has a conversations column of {role, content, thinking, images, tool_calls} messages, with no system message. config turkish english contents akil_yurutme 623 629

## q25 | doc 3 | Amod/mental_health_counseling_conversations
Title: Amod - Mental Health Counseling Conversations
tasks: text-generation, question-answering; languages: English; modalities: text; license: other
Amod/mental_health_counseling_conversations This dataset is a compilation of high-quality, real one-on-one mental health counseling conversations between individuals and licensed professionals. Each exchange is structured as a clear question–answer pair, making it directly suitable for fine-tuning or instruction-tuning language models that need to handle sensitive, empathetic, and contextually aware dialogue. Since its public release in 2023, it has been downloaded over 100,000

# q30: hallucination detection benchmark for language models
Narrative: Data for detecting or evaluating hallucinations or factual errors in LLM outputs. General fact checking of claims is partially relevant.
Documents to judge: 2

## q30 | doc 1 | Helsinki-NLP/mu-shroom
Title: Mu-SHROOM
tasks: token-classification; languages: English, Chinese, Spanish, French, German, Arabic, Hindi, Italian, Czech, Finnish, Swedish, Persian, Catalan, Basque; modalities: text; license: cc-by-4.0
The Mu-SHROOM dataset for Multilingual Hallucination and Overgeneration detection. Mu-SHROOM: Multilingual Shared-task on Hallucinations and Related Observable Overgeneration Mistakes and Related Observable Overgeneration Mistakes Dataset Description Mu-SHROOM is a multilingual dataset for detecting hallucination spans in LLM outputs across 14 languages. It was created for SemEval-2025 Task 3. disclaimer: Mu-SHROOM is not properly a fact-checking dataset, but we

## q30 | doc 2 | Harland/ADQA-Bench
Title: ADQA-Bench
modalities: audio, text; license: apache-2.0
ADQA-Bench: Audio-Dependent Question Answering Evaluation Benchmark This is the official Evaluation Set for DCASE 2026 Challenge Task 5: Audio-Dependent Question Answering (ADQA). The ADQA task focuses on addressing "Textual Hallucination" in Large Audio-Language Models (LALMs) — where models pass audio understanding benchmarks by relying on text prompts and internal linguistic priors rather than actual audio perception. ADQA introduces a rigorous evaluation framework
