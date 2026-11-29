![stop-slop-ko banner](assets/stop_slop_banner.png)

# stop-slop-ko: 한국어 AI 문체(slop) 제거기

한국어 글에서 AI 문체를 줄이는 Claude·GPT용 글쓰기 지침과 실행기.

*(English Summary: Writing guidelines and a Claude/Codex runner for reducing AI-generated writing style ("AI slop") in Korean prose. For a detailed summary, see the [English Summary](#english-summary) at the bottom.)*

---

## 배경

[stop-slop](https://github.com/hardikpandya/stop-slop)에 영감받아 만들었다. 한국어 LLM 출력이 만드는 slop을 개선하고자 한다. 예: 단정 회피 어미(`~라고 할 수 있습니다`), 양비론 반사(`물론 ~한 측면도 있지만`), 그리고 규범 문제(부록)인 이중피동(`보여지다`)·번역투(`~를 통해`, `~에 의해`).

---

## 범위

이 Skill의 목적은 AI 특유의 허황된 표현(slop) 제거다. 문법이 완벽해도 slop일 수 있다. 이중피동·번역투 같은 한국어 규범 문제는 부록으로 분리하여 slop 제거에 초점을 맞췄다.

두 가지 모드로 작동한다. **교정 모드**는 이미 쓰인 글에서 slop을 지우고, **생성 모드**는 한국어 산문을 새로 쓸 때 같은 패턴을 애초에 쓰지 않는다. slop은 고치는 것보다 안 만드는 쪽이 싸다.

규칙에는 적용 범위가 있다. 0단계에서 원문의 레지스터(격식 보고서·이메일·마케팅 카피·기획서 등)를 파악하고, 규칙은 기본 전역이되 레지스터별 면제가 해당 규칙에 명시된다. SNS의 행동 유도 문구, 이메일의 정중한 어미는 잡지 않는다.

패턴 표기:
- **[규범]** — 국립국어원 규범으로 확인 가능한 것
- **[관찰]** — LLM 출력에서 Claude가 반복 분류한 패턴

---

## 주요 패턴

- **말하기**: 서론 선언, 단정 회피 어미, 공허한 결론, 메타 강조
- **구체성**: 사물 주어, 공허한 수식어, 과장 형용사, 막연한 권위 호소
- **구조/리듬**: 접속사 남발, 이분법·양비론 대조, 동어반복, 메타담화, 번호 열거, 단락 리듬, 줄표 남용, 불릿 나열 의존, 표·목록 주변 slop(예고 문장·셀 문단화·이중 서술)

판정 원칙: 목록에 없는 표현은 지워보고, 잃는 정보가 없으면 slop으로 판정한다. 문장을 모두 짧은 단정문으로 바꾸는 과교정도 새 slop이다 — 핵심은 다양성이다.

---

## 핵심 규칙

공허한 표현만 지우고, 원문의 사실·수치·논점은 건드리지 않는다. 추상어를 구체어로 바꿀 때 원문에 근거가 없다는 이유로 사실을 지어내지 않는다.

---

## 사용법

공통 규칙은 `SKILL.md`에 있다. 기술 문서·기획서·소개문은 `references/`의 해당 기준을 함께 읽는다. 여러 장르가 섞인 문서는 구간별로 적용한다.

생성 모드는 초안 작성 뒤 별도 모델 호출로 최종 교정을 거친다. 같은 모델이어도 작성 대화와 분리된 새 세션을 사용한다. 따라서 생성에는 최소 두 번의 호출이 필요하다. 독립 호출을 지원하지 않는 환경에서는 이 절차를 완료할 수 없으며, 프롬프트에 스킬을 붙여 넣는 것만으로 두 호출이 실행되지는 않는다.

- **Claude Code:** `skills/` 폴더 안에 이 폴더를 넣는다.
- **Claude Cowork:** 저장소를 클론하거나 `SKILL.md`와 `references/`를 함께 받아 스킬 폴더에 넣는다.
- **스킬 없이:** `SKILL.md`와 해당 장르의 참고 파일을 프롬프트에 붙여 넣는다.

### 두 단계 실행 스크립트

Python 3와 로그인된 Claude Code 또는 Codex CLI가 있으면 다음 명령으로 작성과 독립 교정을 순서대로 실행한다. `request.txt`에는 요청을, `materials.txt`에는 원재료를 UTF-8로 저장한다.

```sh
python3 scripts/write_ko.py --request request.txt --materials materials.txt --genre general > final.txt 2> run.log
```

`--materials`는 요청 파일에 재료를 함께 적었다면 생략할 수 있다. `--genre`는 `general`, `technical`, `planning`, `marketing` 중 선택한다. 혼합 문서는 요청에 구간별 독자와 목적을 적는다. `--audience`로 독자를 지정하고, `--model`과 `--editor-model`로 작성·교정 모델을 따로 지정할 수 있다. 모델을 생략하면 선택한 CLI의 기본 모델을 쓴다. `--backend codex`로 GPT를 사용한다. `--editor-backend`로 교정 백엔드를 따로 선택할 수 있으며, 백엔드가 다르면 작성 모델 이름을 교정 모델에 넘기지 않는다. `--timeout`은 호출당 제한 시간이며 기본 240초다.

프로그램이 새 CLI 프로세스를 두 번 실행한다. 작성·교정 모두 공통 스킬과 선택한 장르 기준을 받고, 교정은 `references/final-edit.md`도 받는다. 원래 요청·재료와 작성 결과를 교정 호출에 넘긴다. Claude는 safe mode와 도구 비활성화를 사용한다. Codex는 사용자 설정과 AGENTS.md 읽기를 생략하고, 임시 세션·읽기 전용 샌드박스에서 셸 도구와 앱을 끈다. Codex 자체의 기본 지침까지 제거하는 방식은 아니다. 표준 출력에는 교정 결과만, 표준 오류에는 단계 완료와 모델 정보를 기록한다. 원재료와 초안은 로그에 남기지 않는다. CLI 자체의 데이터 보관 정책까지 통제하는 기능은 아니다.

작성 또는 교정에 실패하면 종료 코드 1과 오류를 반환하고 표준 출력은 비워 둔다. 위 셸 리다이렉션은 실행 전에 `final.txt`를 생성하거나 비우므로, 종료 코드가 0일 때만 그 파일을 최종 결과로 사용한다. 모델 호출 성공은 문장 품질이나 사실 정확성을 보증하지 않는다.

GPT로 두 단계를 실행하려면 로그인된 Codex CLI를 사용한다. CLI 0.172.0에서 확인했으며, 이전 버전에서 옵션을 인식하지 못하면 업데이트가 필요하다:

```sh
python3 scripts/write_ko.py --backend codex --request request.txt > final.txt 2> run.log
```

Codex의 이벤트에는 실제 선택된 모델 이름이 없을 수 있다. 이때 로그는 요청 모델 또는 기본 모델 사용 여부만 기록한다. [Codex 비대화형 실행 문서](https://developers.openai.com/codex/noninteractive/)를 참고한다.

스킬만 호출하면 실행기 사용까지 강제되지 않는다. 두 단계 실행 보장이 필요한 작업에는 이 명령을 사용한다.

실패 처리 검사는 `python3 -m unittest discover -s tests -v`로 실행한다.

### ChatGPT에서 직접 사용

`SKILL.md`와 해당 장르의 `references/` 문서를 요청과 함께 전달하면 글쓰기·교정 지침으로 사용할 수 있다. 자동 실행기가 없는 채팅에서는 다음 절차를 수동으로 수행한다.

1. 첫 대화에서 원래 요청·재료·장르·독자를 주고 초안만 작성하게 한다.
2. 별도 새 대화에 같은 요청·재료·공통 스킬·장르 지침, `references/final-edit.md`와 초안을 전달한다. 초안 작성 대화의 추론은 전달하지 않는다.
3. “이 호출은 최종 교정 단계다. 다른 교정자를 호출하지 말고 사실과 조건을 보존하며 교정한 글만 출력하라”라고 요청한다.

같은 대화에서 “다시 검토해”라고 요청한 것은 독립 교정으로 기록하지 않는다. ChatGPT에 파일을 올리는 것만으로 실행기가 설치되거나 두 호출이 자동화되지는 않는다.

---

## 검증 및 한계

스킬 자체 평가 데이터셋은 [`evals/evals.json`](evals/evals.json)(현재 34케이스 — 레지스터별 면제/발동 쌍, 정보 보존·줄표 임계 회귀 검증 포함), 스킬 발동(trigger) 데이터셋은 [`evals/trigger_eval.json`](evals/trigger_eval.json)에서 볼 수 있다.

**2026-11 독립 교정 평가.** 실행기의 호출 분리와 실패 처리를 검증하고 Claude·GPT를 각각 34개 입력으로 평가했다. 독립 교정이 항상 더 좋은 결과를 내지는 않았으며, 정보 누락과 불필요한 설명이 남았다. 실행기는 실험 단계이며 문장 품질 개선을 보증하지 않는다. [비교 조건·결과·실패 사례](evals/20261129/RESULTS.md).

**2026-07 벤치마크 (0.11.0 시점).** 신규 케이스 10종으로 스킬 적용/미적용을 분리 실행했다. 채점은 파이썬 어설션 69개와 블라인드 A/B 판정으로 나눴다. 규칙 준수는 with 100%, without 94.2%. 블라인드 품질은 5:5. without은 양비론 골격과 무출처 권위 호소를 남겼고, 생성 과제에서 재료에 없는 수치를 지어냈다. 기본 모델도 대부분 잡는다. 스킬의 차이는 이 세 패턴에서 났다. 방법과 한계는 [`evals/benchmark/RESULTS.md`](evals/benchmark/RESULTS.md).

<details>
<summary>이전 기록 — 0.4.0 실험 (with 100% vs without 93.1%)</summary>

아래는 0.4.0 시점 실험 기록이다. 테스트 케이스 5개를 Claude로 설계하고 실행했다. 각 케이스는 스킬 적용(with)과 미적용(without) 결과를 어설션 기반으로 비교한다.

| 케이스 | 테스트 항목 | with | without |
|---|---|---|---|
| 보고서 slop | 서론 선언·단정회피·접속부사·공허한 결론 | 6/6 | 5/6 |
| 칼럼 slop | 양비론·이분법·사물주어·막연한 권위·AI 클리셰 | 6/6 | 6/6 |
| 수치 보존 | slop 제거 + 원문 수치 무손실 | 6/6 | 6/6 |
| 과교정 함정 | 에세이 리듬·감정 어휘 보존 | 5/5 | 5/5 |
| 레지스터 유지 | 격식체 유지 + AI 클리셰 제거 | 6/6 | 5/6 |
| **합계** | | **100%** | **93.1%** |

### 분석 및 한계
- **자기참조 구조**: Claude가 생성한 결과물을 Claude가 직접 채점했다. 채점자가 지향하는 교정 방향을 이미 아는 상태에서 평가했기에 점수 차이(Δ = +6.9pt)가 작고 두 버전 모두 높은 점수가 기록되었다.
- **실제 기여점**: 정량 지표상의 격차는 작다. 실제 사용에서 갈리는 지점은 (1) 글의 흐름을 해치는 과교정 방지, (2) '시사점 제공' 같은 한국어 AI 상투어 제거다.

</details>

---

## 참고

이 프로젝트는 Hardik Pandya의 [stop-slop](https://github.com/hardikpandya/stop-slop)에서 영감을 받아 시작되었다. 영어와 다른 한국어 LLM 답변의 어색한 반복 패턴들을 Claude로 수집·정리했다. 규범 조사는 국립국어원 자료를 참고했다.

---

## 기여 및 제보

실제 사용 중 발견되는 아래의 문제들은 **GitHub Issues**나 **Pull Requests**로 제보 바란다.

* 문맥이 왜곡되거나 원본 정보가 유실되는 **과교정(Overcorrection) 사례**
* AI가 썼음이 명백함에도 스킬이 잡아내지 못하고 넘어가는 **신규 slop 패턴 및 상투어**
* 프롬프트 효율성을 높이기 위한 개선 아이디어

유지보수 원칙: 규칙과 예시를 고칠 때 그 규칙을 이 문서 자신에게 먼저 적용한다. 권장 예시(After)가 규칙을 어기는 것이 가장 흔한 회귀다.

## 저자

Lim Leesol ([@limleesol](https://github.com/limleesol))

---

## 라이선스

MIT — [LICENSE](LICENSE)

---

## English Summary

`stop-slop-ko` provides Korean writing guidelines and a two-call Claude/Codex runner for reducing AI-generated writing style (often referred to as "AI slop").

While the original [stop-slop](https://github.com/hardikpandya/stop-slop) by Hardik Pandya focuses on English writing, this repository addresses unique Korean LLM artifacts, such as double passives, English-to-Korean translationese particles, excessive hedging/vagueness, and artificial politeness. Rules are register-aware in scope (per-register exemptions for emails, SNS copy, spec documents), and table-adjacent slop patterns cover workplace documents.

### Core Goals
- **De-slop Korean LLM Output**: Detect and remove typical AI clichés and awkward stylistic traits observed in Korean LLM responses.
- **Strict Information Preservation**: Ensure that editing is strictly subtractive (removing slop phrases) without altering the source text's facts, figures, or arguments. No details are fabricated.

### Methodology & Evaluation
- **AI-Assisted Curation**: Leveraging Claude's capabilities, we collected, classified, and organized repetitive patterns of stylistic defects from various Korean LLM outputs.
- **Benchmark & Testing**: Evaluated using trigger and quality datasets to verify the prompt's stability.
  - **Trigger Accuracy**: Tested query classification models using a dataset of trigger/no-trigger scenarios ([evals/trigger_eval.json](evals/trigger_eval.json)).
  - **Output Quality & Preservation**: Evaluated quality using structured test cases and assertion-based grading ([evals/evals.json](evals/evals.json)).
- **Limitations**: The evaluation is self-referential, as the outputs generated by Claude were graded by Claude itself. Despite this constraint, the tests were conducted systematically to establish baseline reliability.
