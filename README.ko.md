# Research Discovery

[English](README.md) · [설치](#설치) · [동작 방식](#동작-방식) · [검증 범위](#검증-범위)

연구 아이디어를 가장 가까운 선행연구와 비교합니다. 기존 논문에서 이미 입증한 내용과 새로 검증할 부분을 구분하고, 근거가 되는 본문 위치와 목표 학회의 공식 모집 범위를 정리합니다.

```text
mmWave 레이더를 활용한 ACM SenSys 연구 시나리오 두 가지를 비교해줘.
가장 가까운 논문과 관련 본문 위치를 연결하고, 확인된 차이와 아직 판단하기 어려운
부분을 나눠서 설명해줘.
```

## 설치

macOS 또는 Linux에서 Python 3.11, Git, Bash, curl 또는 wget이 필요합니다. 사용할 에이전트는 별도로 설치하고 로그인하세요. 실행 전 [설치 코드](tools/install.py)를 검토할 수 있습니다.

```sh
git clone https://github.com/legojeon/research-discovery.git
cd research-discovery
```

원하는 도구의 명령을 실행한 뒤 새 대화에서 호출하세요. 여러 도구를 쓴다면 각 명령을 한 번씩 실행하면 됩니다.

| 도구 | 설치 명령 | 호출 | 기본 설치 폴더 |
| --- | --- | --- | --- |
| [Codex](https://developers.openai.com/codex/skills/) | `./install.sh --target codex` | `$research-discovery` | `~/.codex/skills` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `./install.sh --target claude-code` | `/research-discovery` | `~/.claude/skills` |
| [Google Antigravity](https://antigravity.google/docs/skills/) | `./install.sh --target antigravity` | `/research-discovery` | `~/.gemini/config/skills` |

릴리스 ZIP을 받았다면 압축을 푼 폴더에서 같은 명령을 실행하세요. 실행 권한이 없다면 `sh install.sh --target codex`처럼 사용하세요. Python 위치를 지정하려면 명령 앞에 `PYTHON=/path/to/python3.11`을 붙이세요. Codex와 Claude Code는 각각 `CODEX_HOME`과 `CLAUDE_CONFIG_DIR`에 지정한 절대 경로도 지원합니다. Google용 설치 대상은 로컬 Antigravity 에이전트입니다. Gemini 웹 채팅과 Gems는 지원 대상에서 제외됩니다.

### 확인과 업데이트

```sh
./install.sh --target claude-code --dry-run
./install.sh --target claude-code --check
```

- `--dry-run`은 파일을 변경하지 않고 설치 경로를 보여줍니다. `--check`는 설치된 의존성, 하이브리드 검색과 보고서 생성을 로컬에서 검사합니다.
- 설치기는 [Microsoft ResearchStudio의 고정 버전](https://github.com/microsoft/ResearchStudio/tree/e1aa159942687f5828b935eace36c02fb64ad7f3/ResearchStudio-Idea)에서 세 스킬을 가져와 Research Discovery와 함께 설치합니다. 압축 파일과 [MiniLM](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) 파일은 SHA-256으로 확인합니다. 캐시, Python 가상환경과 모델은 `~/.local/share/research-discovery`에서 공유합니다.
- 같은 이름의 스킬이 있으면 설치가 멈춥니다. 기존 수정 사항을 확인한 뒤 `./install.sh --target claude-code --upgrade`처럼 실제 대상에 맞게 실행하세요. 기존 네 스킬 폴더를 설치 폴더의 상위 경로에 백업하고 교체합니다. 개별 스킬 안의 `.env`는 먼저 안전한 위치로 옮기세요. 기존 조사 폴더는 분리해 두세요. 공유 가상환경은 같은 위치에서 갱신됩니다.
- 제거할 때는 해당 도구의 스킬 폴더에서 `research-discovery`, `paper-search`, `idea-spark`, `scoop-check`를 다른 위치로 옮기세요. 이전 설치본이 있다면 백업에서 복원하세요. 다른 도구가 공유 환경을 쓰는 동안에는 그대로 두세요.

### OpenAlex 키 설정

에이전트의 비밀정보 설정이나 실행 환경에 `OPENALEX_API_KEY`를 등록하세요. Microsoft 검색 도구는 `~/.claude/skills/.env`처럼 **각 도구의 스킬 상위 폴더**에 둔 파일도 읽습니다. 기존 항목을 보존하고 본인만 읽도록 권한을 제한하세요. 같은 환경의 다른 스킬도 접근할 수 있습니다. 설치기가 다른 도구의 키를 복사하지는 않습니다.

```dotenv
OPENALEX_API_KEY=본인의_키
```

키를 Git에 올리거나 채팅에 붙여 넣지 마세요. 문헌 조회에는 검색어와 공개 식별자가 외부 서비스로 전송됩니다. 미공개 아이디어는 공개 가능한 용어로 검색하세요. 인증이나 호출 제한으로 확인하지 못한 범위는 결과에 표시합니다.

## 동작 방식

| 구성 요소 | 역할 |
| --- | --- |
| Microsoft Paper Search | 여러 출처에서 논문을 찾고 원래 결과를 보존합니다. |
| Microsoft Idea Spark | 주제별 가설을 구체화하고 자체 검증 절차를 수행합니다. |
| Microsoft Scoop Check | 제안한 문제와 해결 방법을 가까운 선행연구와 대조합니다. |
| Research Discovery | 세 스킬을 연결하고 논문 순서, 인용 정보, 원문 위치를 확인합니다. 남은 차이를 공식 학회 모집 범위와 실제 게재 사례에 연결합니다. |

[실행 안내](skills/research-discovery/references/run.md)에 작업 폴더와 근거 기록 방법이 있습니다. 연구 과정은 에이전트가 수행하고 Python 도구는 검색과 기록 검증을 돕습니다. 주제마다 개별 검증을 수행해 시간과 모델 사용량이 늘어날 수 있으므로 처음에는 한 주제로 시작하는 편이 좋습니다. 기본 보고서 언어는 한국어입니다.

BM25와 MiniLM의 제목 검색 순위를 결합하고 원본 결과를 모두 보존합니다. DOI 또는 arXiv 식별자와 논문 제목을 대조하고, 저장된 본문에서 인용 위치와 변경 여부를 확인합니다. 인용문이 주장을 뒷받침하는지는 직접 검토해야 합니다. 검색 결과가 없다는 사실만으로 신규성을 확정하지 않습니다. 아이디어 순위와 채택 확률은 제공하지 않습니다.

## 검증 범위

Apple Silicon macOS와 Python 3.11에서 확인했습니다. Linux와 각 플랫폼에서 로그인 후 진행하는 전체 연구 과정은 검증하지 않았습니다.

| 항목 | 결과 |
| --- | --- |
| Codex·Claude Code | 각 도구가 네 스킬을 모두 인식했습니다. |
| Antigravity CLI | 설치와 로컬 스크립트가 통과했습니다. 스킬 목록은 로그인 단계에서 확인이 중단됐습니다. |
| 검색과 본문 추출 | 세 설치본에서 새로 조회한 Crossref 논문 5편과 저장한 레이더 검색 결과 24편의 순서가 각각 일치했습니다. 공개 arXiv PDF에서 본문도 추출했습니다. |
| 오프라인 테스트 | `python3.11 -B -m unittest discover -s tests`로 합성 데이터 기반의 근거 검사, 검색, 설치 보호, 실패 복구를 확인합니다. |

이 검사는 프로그램 동작을 확인합니다. 실제 연구 결과의 품질은 모델과 자료 접근 범위, 근거 해석에 따라 달라집니다. 과거 연구 기록과 인증 정보는 배포본에 들어 있지 않습니다.

## 라이선스

직접 작성한 코드와 문서에 [MIT 라이선스](LICENSE)를 적용합니다. Microsoft와 독립적으로 개발한 프로젝트입니다. 외부 스킬은 설치 시 원래 라이선스와 함께 내려받습니다. [외부 구성 요소 안내](THIRD_PARTY.md)를 참고하세요.
