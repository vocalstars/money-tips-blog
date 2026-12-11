---
title: "구글 AI Ultra, 외부 코딩 에이전트 7곳 공식 개방 — 별도 한도와 꼭 볼 데이터 약관"
slug: google-ai-ultra-external-coding-agents
category: ai
date: 2026-12-11
updated: 2026-12-11
description: "구글이 개인용 Google AI Ultra 구독을 OpenClaw·OpenCode·Amp 등 외부 코딩 에이전트 7곳에 공식 개방했습니다. 지원 모델과 별도 한도, 유료 구독인데도 적용되는 데이터 약관 주의사항을 정리했습니다."
tags: [GoogleAIUltra, Gemini4, 코딩에이전트, OpenClaw, OpenCode]
---

구글 딥마인드가 현지시간 2026년 12월 9일(한국시간 10일), **Google AI Ultra 개인 구독자가 외부 코딩 에이전트에서도 Gemini 4 모델을 바로 쓸 수 있는 파일럿 프로그램**을 시작했습니다. 구글은 [공식 블로그](https://blog.google/innovation-and-ai/technology/developers-tools/google-ai-ultra-eligible-coding-agents/)에서 대상 앱·모델·기간을 함께 밝혔습니다. 그동안 비공식 플러그인이나 Antigravity 로그인 재사용은 약관 위반으로 정지 사유가 됐는데, 처음으로 공식 연결 통로가 열린 것입니다.

다만 **유료 구독인데도 데이터 처리 기준이 일반 유료 API와 다르게 적용**되므로, 회사 코드나 기밀 프로젝트에 연결하기 전에 조건을 먼저 확인해야 합니다.

## 핵심 요약 한눈에

| 항목 | 내용 (2026년 12월 10일 기준) |
| --- | --- |
| 시범 운영 기간 | 2026년 12월 9일 ~ 2027년 1월 9일 (30일 파일럿) |
| 지원 외부 도구 (7종) | Amp, fx from Vercel, Hermes Agent, omp, OpenClaw, OpenCode, Pi |
| 사용 가능 모델 (4종) | Gemini 4 Neon, Gemini 4 Carbon, Gemini 4 Hydrogen, Gemini 3.5 Flash-Lite |
| 한도 방식 | 기존 Antigravity·Gemini 앱·AI Studio 한도와 **별도 월간 한도** (7개 앱 공용) |
| 이용 가능 계정 | 개인 `@gmail.com` Google AI Ultra 구독자 및 가족 요금제 관리자 |
| 제외 대상 | 공유 가족 구성원, AI Pro·Plus, Workspace·교육·기업용 Ultra |

## 1. 무엇이 달라졌나

기존에는 Google AI Ultra(Ultra 5x 월 $99.99 / Ultra 20x 월 $199.99)를 구독해도 외부 코딩 에이전트에서 쓰려면 별도 Gemini API 키를 발급받아 종량제 과금을 내야 했습니다.

이번 파일럿에서는 지원 앱 설정에서 **Google AI Ultra plan**을 선택해 개인 구글 계정으로 로그인하면, 추가 요금 없이 4종의 Gemini 모델을 추론 전용으로 호출할 수 있습니다.

- **기존 한도 유지**: 외부 도구에서 쓴 사용량은 Google Antigravity, Gemini 앱, Google AI Studio의 기존 주간/월간 한도를 깎지 않습니다.
- **권한 범위 제한**: 연결 시 추론 요청 권한만 부여되며, Gmail·Google Drive·Gemini 대화 내역이나 결제 정보에는 접근하지 않습니다.
- **한도 소진 후**: 외부 앱용 월간 한도를 다 쓰면 429 오류가 반환되며, 이때는 Gemini API 키(Ultra 구독에 포함된 월간 프로모션 크레딧 활용 가능)를 연결해 이어 쓸 수 있습니다.

## 2. 지원 모델 4종, 언제 무엇을 고를까

| 모델 | 특징 | 추천 용도 |
| --- | --- | --- |
| Gemini 4 Carbon | 가장 높은 추론 성능 | 긴 호흡의 아키텍처 설계, 깊은 디버깅, 복잡 리서치 |
| Gemini 4 Neon | 깊은 추론 + 빠른 완료 속도 | 소프트웨어 엔지니어링·지식 작업 주력 |
| Gemini 4 Hydrogen | 빠른 응답과 효율 | 일상적인 대화형 코딩, 가벼운 에이전트 작업 |
| Gemini 3.5 Flash-Lite | 저지연·고처리량 | 빠른 검색, 백그라운드 보조 작업 |

큰 추론 모델(Carbon·Neon)일수록 공용 월간 한도가 더 빨리 소진되며, 정확한 월간 토큰/요청 상한은 아직 공개되지 않아 연결 후 앱 내 사용량 표시로 확인해야 합니다.

## 3. 꼭 확인해야 할 '데이터 약관' 주의사항

이번 개방에서 가장 조심해야 할 부분은 **프라이버시 약관**입니다. 구글 공식 안내와 기술 매체 보도에 따르면, 개인 Ultra 구독으로 외부 코딩 앱에 연결한 요청은 Gemini API의 ['무료 서비스(unpaid services)' 약관](https://aistudio.google.com/docs/terms#unpaid-services)을 따릅니다.

- **학습 및 검토 가능성**: 입력한 프롬프트, 소스 코드, 도구 호출 내역, 모델 응답이 구글 제품 및 AI 모델 개선에 활용될 수 있으며, 사람 검토자가 열람할 수 있습니다(유럽경제지역·스위스·영국 제외).
- **구글의 권고**: 구글 스스로도 기밀 코드, 규제 대상 기업 코드, 상업용 프로젝트에는 개인 Ultra 연결 대신 **유료 Gemini API 키**를 사용하라고 안내했습니다. (유료 API 키 경로는 프롬프트와 응답을 모델 학습에 사용하지 않습니다.)

## 정리: 어떻게 쓰는 게 안전할까

- **개인 사이드 프로젝트·학습·프로토타이핑**: 별도 비용 없이 Gemini 4를 OpenCode나 OpenClaw 등에서 테스트하기 좋은 기회입니다.
- **업무·고객사 코드·보안이 중요한 저장소**: 반드시 유료 Gemini API 키를 연결하거나, 기존 Antigravity·기업용 환경을 이용하는 편이 안전합니다.

## 자주 묻는 질문

### Google AI Pro 요금제에서도 외부 코딩 에이전트를 연결할 수 있나요?
아니요. 이번 30일 파일럿은 개인 Google AI Ultra 구독자와 가족 요금제 관리자만 대상이며, Pro·Plus와 공유 가족 구성원, Workspace·교육용 계정은 제외됩니다.

### 여러 외부 앱을 동시에 연결하면 한도가 각각 생기나요?
아니요. 7개 지원 앱(Amp, OpenCode, OpenClaw 등)을 여러 개 연결하더라도 외부 앱용 월간 한도는 하나를 함께 공유합니다.

## 참고 및 출처

2026년 12월 11일 기준으로 확인한 원문입니다. 파일럿 기간·지원 앱·모델·한도는 바뀔 수 있으니 연결 전에 구글 안내를 다시 확인하세요.

- [Google 공식 블로그 — Try your Google AI Ultra plan in eligible coding agents](https://blog.google/innovation-and-ai/technology/developers-tools/google-ai-ultra-eligible-coding-agents/) (2026. 12. 9)
- [Google AI Studio 안내 — Use your Google AI Ultra plan in eligible coding agents](https://aistudio.google.com/docs/google-ai-plan-in-other-apps) — 지원 앱·자격·데이터 처리 조건
- [Gemini API 추가 약관 — Unpaid Services](https://aistudio.google.com/docs/terms#unpaid-services)
- [9to5Google — Google letting AI Ultra subscribers use Gemini 4 in other coding agents](https://9to5google.com/2026/12/09/google-ai-ultra-gemini-agents/) (2026. 12. 9)
- [Neowin — Google AI Ultra adds third-party coding agent support, but there's a privacy catch](https://www.neowin.net/news/google-ai-ultra-adds-third-party-coding-agent-support-but-theres-a-privacy-catch/) (2026. 12. 10)
