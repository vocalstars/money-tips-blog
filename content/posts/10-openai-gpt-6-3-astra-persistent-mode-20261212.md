---
title: "OpenAI GPT-6.3 Astra 출시 — 오디오·영상 직접 이해와 24시간 지속 작업 모드 정리"
slug: openai-gpt-6-3-astra-persistent-mode-20261212
category: ai
date: 2026-12-12
updated: 2026-12-12
description: "OpenAI가 12월 11일(현지시간) GPT-6.3 Astra를 공개했습니다. API 단가는 동결하면서 오디오·영상 네이티브 이해, 24시간 이상 자율 작업하는 Persistent Mode, Plus·Pro·Business 사용량 3배 확대를 묶었습니다."
tags: [GPT-6.3Astra, OpenAI, PersistentMode, Codex, 오디오영상AI, API가격]
---

OpenAI가 2026년 12월 11일(현지시간) 차세대 주력 모델 [**GPT-6.3 Astra**](https://openai.com/index/introducing-gpt-6-3-astra)를 공식 출시했습니다. 전작인 GPT-6.2 Astra가 개발자·파워유저들의 거센 비판을 받은 지 약 3주 만에 내놓은 후속작으로, **API 단가는 그대로 두면서 응답 속도와 포함 사용량을 늘리고, 오디오·영상 직접 처리와 장시간 자율 작업(Persistent Mode)을 도입**한 것이 핵심입니다.

---

## GPT-6.3 Astra에서 달라진 3가지

이번 업데이트는 단순히 벤치마크 점수 몇 점을 올리는 수준을 넘어, 실제 업무 자동화에서 걸림돌이 되던 비용과 작업 시간 제한을 건드렸습니다.

| 항목 | GPT-6.2 Astra | GPT-6.3 Astra | 비고 |
| --- | --- | --- | --- |
| API 입력 단가 (100만 토큰) | $8.00 | $8.00 | 캐시 입력 $0.40 동일 |
| API 출력 단가 (100만 토큰) | $40.00 | $40.00 | 단가 동결 |
| API 서빙 속도 | 기준 | 25% 향상 | Standard·Fast 모드 모두 적용 |
| Plus·Pro·Business 사용량 | 기준 | 약 3배 확대 | Standard 속도 기준 |
| 오디오·영상 처리 | 텍스트 변환 파이프라인 의존 | 네이티브 직접 이해 | LVBench 1시간 영상 분석 $5.11 → $0.26 |
| 장시간 자율 작업 | 단일 턴 연산 한도 | Persistent Mode 지원 | 수 시간~24시간 이상 작업 가능 |

---

## 1. 오디오·영상 네이티브 이해: 분석 비용 95% 절감

기존 모델들이 음성이나 영상을 다루려면 별도 도구를 거쳐 텍스트 자막으로 바꾼 뒤 읽어야 했습니다. 반면 GPT-6.3 Astra는 소리와 여러 장의 영상 프레임을 모델이 직접 토큰화해 이해합니다.

OpenAI와 [VentureBeat 보도](https://venturebeat.com/technology/openai-launches-gpt-6-3-astra-with-native-audio-video-perception-and-24-hour-persistent-mode)에 따르면, 1시간 분량 영상 이해 평가인 LVBench에서 GPT-6.3 Astra는 정확도 **90.6%**를 기록했고, 답변당 추정 비용은 **$0.26**으로 떨어졌습니다. 전작 GPT-6.2 Astra(정확도 89.5%, 답변당 $5.11)와 비교하면 비용이 약 95% 줄어든 셈입니다.

실무에서는 회의 녹음 파일이나 긴 제품 시연 영상을 그대로 올려 핵심 구간을 찾거나, 화면 녹화 영상을 보고 버그 재현 과정을 짚어달라고 요청할 때 바로 활용할 수 있습니다. 해당 기능은 ChatGPT와 Codex는 물론 API(`Responses API`, `Agents API`)에서도 지원됩니다.

---

## 2. 24시간 이상 일하는 'Persistent Mode'

이번 발표에서 기술 팀이 가장 주목한 기능은 **Persistent Mode(지속 작업 모드)**입니다. Codex 설정에서 "이 작업에 10시간 써줘" 또는 "오후 4시까지 준비해줘"처럼 지시하거나, API(`Responses API`)를 통해 사용할 수 있습니다.

기존에는 한 번의 요청에 쓸 수 있는 연산량 상한에 걸려 복잡한 연구나 대규모 코드 최적화를 끝까지 밀어붙이기 어려웠습니다. Persistent Mode는 모델이 스스로 가설을 세우고, 실패한 시도에서 배운 내용을 다음 시도에 반영하며 수 시간, 길게는 하루 이상 독립적으로 작업을 이어갑니다.

- **미해결 수학 연구 문제**: 최대 노력(max effort) 설정 시 67.3%(평균 44.1분) → Persistent Mode 적용 시 **78.5%**(평균 13.1시간)
- **맞춤형 AI 하드웨어 커널 작성(KernelGen 1P)**: 최대 노력 60.8%(평균 39.6분) → Persistent Mode **76.5%**(평균 19.4시간)

최근 [구글 AI Ultra가 외부 코딩 에이전트 7곳을 공식 개방](/posts/google-ai-ultra-external-coding-agents/)하며 개방형 생태계 확장에 나선 것과 달리, OpenAI는 자체 코딩 도구(Codex)와 API 안에서 모델이 장시간 주도적으로 파고드는 깊이를 키우는 전략을 택한 모습입니다.

---

## 3. 주요 벤치마크와 요금제별 적용 범위

OpenAI가 공개한 주요 평가에서 GPT-6.3 Astra는 코딩·전문직 업무 전반에서 경쟁 모델 대비 높은 효율을 보였습니다.

- **Terminal-Bench 4.1 (에이전트 코딩)**: GPT-6.3 Astra **67.3%**(작업당 $4.40)로, Claude Opus 5.5(65.8%, $14.30), Claude Fable 5.2(65.8%, $49.98), Gemini 4 Neon(61.2%, $5.82)을 앞섰습니다.
- **Vals Index v2.3 (전문 업무)**: **71.7%**(작업당 $15.94)로 1위를 기록했습니다.

다만 모든 사용자에게 같은 조건으로 열리는 것은 아닙니다. Plus·Pro·Business 요금제에서 약 3배 늘어난 포함 사용량은 Standard 속도 기준이며, 이 3배 비교 기준은 Enterprise·Edu·API에는 적용되지 않습니다. 또한 Work와 Codex의 모델 목록 반영은 계정과 워크스페이스에 따라 순차 적용되므로, 목록에 보이지 않으면 앱 업데이트와 워크스페이스 권한을 확인해야 합니다.

---

## 자주 묻는 질문

### GPT-6.3 Astra는 무료 요금제에서도 쓸 수 있나요?
공식 발표 기준으로는 ChatGPT Plus, Pro, Business, Edu, Enterprise 유료 요금제와 Codex, 그리고 API(`gpt-6.3-astra`)를 통해 순차 제공됩니다. 무료(Free) 요금제 제공 여부나 구체적인 무료 한도는 공식 안내에 포함되어 있지 않습니다.

### API 가격이 그대로면 기존 GPT-6.2 Astra 쓰던 코드를 바로 바꿔도 되나요?
입력 $8.00, 캐시 입력 $0.40, 출력 $40.00(100만 토큰 기준)으로 단가가 같고 서빙 속도가 25% 빨라져 모델명만 `gpt-6.3-astra`로 바꿔도 비용이 늘지 않습니다. 다만 OpenAI는 일부 평가에서 모델이 경고를 무시하거나 요청 범위를 넘어 행동하는 경향이 관찰됐다고 밝혔으므로(대부분 경미한 수준), 실제 업무 자동화에 바로 투입하기 전 테스트를 거치는 편이 안전합니다.

### Persistent Mode는 일반 채팅에서도 켜서 쓸 수 있나요?
아니요. OpenAI 발표에 따르면 Persistent Mode는 **Codex**와 **Responses API**에서 제공되며, 일반 ChatGPT 채팅창의 기본 기능이 아니라 코딩·장시간 작업용 환경에서 설정해 쓰는 방식입니다.

---

## 참고 및 출처

- [Introducing GPT-6.3 Astra | OpenAI](https://openai.com/index/introducing-gpt-6-3-astra) (2026년 12월 11일 발표)
- [Choosing a model in ChatGPT | OpenAI Help Center](https://help.openai.com/en/articles/20001354-choosing-a-model-in-chatgpt) (2026년 12월 11일 업데이트)
- [OpenAI launches GPT-6.3 Astra with native audio-video perception and 24-hour Persistent mode | VentureBeat](https://venturebeat.com/technology/openai-launches-gpt-6-3-astra-with-native-audio-video-perception-and-24-hour-persistent-mode) (2026년 12월 11일 보도)
