# AI 필독 — NAS 프로젝트 작업 인계 및 시작 규칙

## 2026-12-28 그래픽카드 장착 후 NAS 데이터 SSD 미인식 진단

- 사용자 요청은 그래픽카드를 기존 NVMe 확장카드 자리에 꽂고 확장카드를 아래로 옮긴 뒤 나타난 파일관리자 503 확인이다. Tailscale을 켠 뒤 SSH로 운영 NAS에 접속했다. 운영 Git은 `0321f50`이고 작업 트리는 깨끗했다.
- Debian은 GIGABYTE GP-AG4500G 512GB에서 정상 부팅했고 외장 Radeon도 PCI 목록에 있다. 기존 Crucial CT2000P3PSSD8 2TB는 `lsblk`에 없고 PCI 목록에도 두 번째 NVMe 컨트롤러가 없다. systemd는 부팅 시 데이터 UUID `5d6f2c61-121b-4ce1-afdb-37d0daf49941`를 기다리다 시간 초과했고 `/mnt/nas` 마운트는 inactive다. 공개 첫 화면은 HTTP 200이며 파일 API의 503은 저장소 보호 동작이다.
- 메인보드는 ASUS TUF GAMING B550M-PLUS다. 아래 긴 슬롯은 PCIe 3.0 x4를 지원하고 보드에 NVMe 대응 M.2 소켓 두 개가 있다. SSD 자체·어댑터 접촉·슬롯 링크 중 어느 쪽이 원인인지는 미확정이다. 설정 변경 없이 점검했고 하드웨어 확인이 남았다.
- NAS를 정상 종료하고 전원을 분리한 뒤 카드와 SSD 접촉을 확인한다. 빠른 복구 시험은 이전에 작동한 슬롯 배치로 원복하는 것이다. 그래픽카드를 유지하려면 비어 있고 실제 인식되는 보드 M.2 소켓 또는 아래 슬롯에서 BIOS 인식을 확인한다. 기존 데이터 SSD는 초기화하지 않는다. 인식 뒤 UUID와 `findmnt --mountpoint /mnt/nas`, 실제 파일 목록을 대조한다.

## 2026-11-13 RHWP 뷰어→에디터 전환 수정·운영 배포

- 사용자 요청: NAS가 다시 켜진 상태에서 배포 전에 RHWP 파일 뷰어는 열리지만 `에디터`를 눌러도 편집 모드로 바뀌지 않는 문제를 확인하고 수정한다.
- 직접 원인: `FileViewer`가 렌더마다 새 `viewStateDescriptor` 객체를 만들어 RHWP의 저장 상태 복원 effect가 반복됐다. 비동기로 늦게 도착한 persisted `viewer` 상태가 사용자의 `editor` 클릭을 다시 덮을 수 있었다. `initialMode`도 최초 mount에서만 읽어 이미 열린 창의 새 편집 요청을 반영하지 못했다. 서버 SVG 렌더가 성공해도 에디터에 필요한 원본 buffer fetch가 실패하면 편집할 수 있는데, 기존 코드는 그 이유를 숨겼다.
- 수정: `RhwpDocumentViewer`의 descriptor를 `kind/path/noteId` primitive 기반으로 안정화했다. 사용자·외부 모드 선택 revision 이후 도착한 오래된 상태 복원 응답은 무시한다. 이미 열린 창에 새로 들어온 viewer→editor 요청은 상승 edge에서 한 번만 반영해 편집 모드로 승격하되 이후 사용자가 뷰어로 돌아가는 선택은 막지 않는다. 원본 buffer를 준비하는 동안 `에디터 준비 중`을 표시하고 HTTP 실패 이유를 노출한다. legacy `NAS.js` 파일 창도 `preferEditMode`을 보존·전달한다. 순수 정책 파일과 회귀 테스트를 추가했다.
- 검증: NAS Linux에서 RHWP mode/focus/save 3개 suite, 10/10 tests가 통과했다. backend 61/61 test files, frontend production build와 react-pdf/PDF.js exact gate가 통과했다. 운영 번들 `main.f01806eb.js`를 `/var/www/html`에 배포했고 실제 live index와 일치한다.
- 운영 상태: `msp-backend` online 및 `pm2 save`, `ssh`, `tailscaled`, `nginx`, `docker`, `pm2-root`, `cloudflared` active, 내부 `127.0.0.1:3030`과 공개 HTTPS 200을 확인했다. 배포 전 백업은 `/home/limchanyoung/deploy-backups/20261113-rhwp-agent-9fec552/frontend`다.
- 검증 경계: 브라우저 자동 제어가 현재 NAS 탭의 URL을 안전하게 식별하지 못해 중단되었으므로 로그인된 실제 HWP/HWPX 문서에서 에디터 클릭→문자 입력→저장→뷰어 복귀 화면은 직접 관찰하지 못했다. 코드·자동 회귀·빌드·운영 번들 검증은 완료됐고 다음 실제 사용자 세션에서 이 4단계를 확인한다.
- 기록: 코드 커밋은 `9fec552`다. `docs/NAS_PROJECT_LOG.xlsx`의 Request_Archive, Patch_Log, Do_Not_Break, Feature_Index, Relation_Map, Code_Map, Generated_Check, Office_Viewers를 갱신했다. 수식 오류 0건, 새 한글 깨짐 없음, 변경 범위 렌더를 확인했다.
- 동시 반영: 직전 Agent 1.11.8/Provider 1.4.4의 표적 Explorer 갱신과 회전형 기기 토큰 변경도 같은 NAS fast-forward에 포함돼 운영 배포됐다. 설치파일 SHA-256은 Setup `25bb9805012e98d6b89d80a542741afdb5bb872625ae58e5e9e12bd3046f5b4a`, Agent `6949436fbb67b62eb6ca2fa0498e65dcfe385633800ef44d5bc28c5a76729194`, Provider `3deb32e096fff3668ce890498d0317269e33d415fc4a2607bccb08ed6b010a7a`다. 현재 Windows `user` 프로필에는 설치된 Agent/SyncRoot/DPAPI token이 없어 재부팅·tray·Explorer 깜빡임·양방향 동기화·토큰 회전·로그아웃/revoke 실PC E2E는 `PENDING-NAS-DRIVE-1118-DEPLOY-20261113` 같은 행에 계속 남긴다.

## 2026-11-13 NAS Drive 바탕화면 깜빡임·기기 토큰 수명 보완

- 사용자 요청: Windows NAS Drive 실시간 연동 중 바탕화면이 계속 깜빡이는 문제를 바로잡고, 장치 토큰을 무기한 방치하지 않도록 정확한 수명·회전·로그아웃 경계를 구현한다.
- 직접 원인: Agent와 CFAPI Provider가 상태 변경마다 `SHCNE_ASSOCCHANGED` 전역 브로드캐스트, `ie4uinit.exe -show`, 중복 디렉터리 알림, 열린 Explorer의 `Refresh()`를 실행했다. `configure-view`도 15초마다 창을 강제 새로고침했다. 이는 파일 상태 표시보다 넓은 Windows 셸·Desktop을 반복 재로딩해 깜빡임을 만들 수 있다. `agent-health.json`도 동일 상태를 3초마다 다시 썼다.
- 셸·쓰기 수정: Agent 1.11.8과 Provider 1.4.4에서 전역 `SHCNE_ASSOCCHANGED`, `ie4uinit`, 중복 지연 refresh와 Explorer `window.Refresh()`를 제거했다. SyncRoot·`desktop.ini`·부모 폴더만 표적 갱신하고 JS와 Provider의 중복 알림을 피한다. Explorer view 재설정 주기는 60초로 낮추고 health 파일은 상태·메시지·계정이 실제 달라질 때만 쓴다. namespace icon registry도 값이 달라질 때만 기록한다.
- 토큰 경계: 기존 서버 SHA-256 hash-only 저장과 Windows CurrentUser DPAPI는 유지한다. 새 `rotating-v1` Agent가 capability를 알리면 현재 토큰은 90일 만료, 발급 30일 뒤 자동 회전, 이전 토큰은 7일 grace를 적용한다. 서버 `linked_devices.json`에는 current/previous hash와 발급·만료 시각만 저장한다. 새 raw token은 HTTPS heartbeat의 `private, no-store` 응답으로 한 번 전달하고, Agent가 DPAPI 파일에 원자 저장한 뒤에만 메모리 값을 바꾸고 Provider를 재시작한다. 로그아웃·기기 해제는 current/previous token 필드를 모두 제거한다.
- 호환성: 구형 Agent는 capability를 보고하기 전까지 갑자기 만료시키지 않는다. 1.11.8로 업데이트된 뒤 수명 메타데이터를 초기화하고 이후 회전한다. 새 토큰 저장 실패 때 기존 토큰과 서버의 7일 grace가 남아 연결 단절을 피한다. raw token을 로그·프로필·workbook에 기록하지 않는다.
- 검증: Agent/Provider/Setup self-test와 재빌드, Node 구문·diff 검사가 통과했다. 로컬 backend test 파일 61/61이 통과했고 환경 의존 항목만 skip됐다. 최종 `deviceAgentTokenLifecycle`, `windowsAgentShellRefresh`, `deviceSyncSecurity` 집중 회귀검사도 통과했다. 생성 버전은 Agent/Setup 1.11.8, Provider 1.4.4다.
- 현재 PC 경계: 현재 Windows `user` 프로필에는 NAS Drive 프로세스, SyncRoot, 설정, DPAPI token, HKCU Run 항목이 없어 사용자가 본 기존 설치의 깜빡임을 이 프로필에서 실재현할 수 없었다. 소스의 전역 refresh 결함은 독립적으로 확인·수정했다.
- 운영 후속: NAS가 복구되어 코드·설치파일 배포, backend restart/save, 서비스·HTTP 검증까지 완료했다. 다만 현재 Windows `user` 프로필에는 설치된 Agent/SyncRoot/DPAPI token이 없어 실제 PC 설치·업데이트, 재부팅·tray·Explorer 상태열·양방향 동기화·회전 모의·logout/revoke E2E가 남았다. `PENDING-NAS-DRIVE-1118-DEPLOY-20261113`의 같은 보류 행을 `운영 배포 완료 · 실PC E2E 대기`로 갱신했다.
- 프로젝트 메모리: `docs/NAS_PROJECT_LOG.xlsx`의 Request_Archive, Patch_Log, Do_Not_Break, Feature_Index, Relation_Map, Code_Map, API_Routes, Data_Files, Generated_Check, 보류 작업을 갱신했다. artifact-tool 재열기에서 수식 오류 0건, 새 한국어 깨짐 없음, 변경 범위 렌더를 확인했다. 기존 모지바케 검색 8건은 과거 인코딩 장애 설명에 이미 존재하던 문자열이다.

## 2026-09-07 PDF 주석·영역 텍스트 복사 운영 배포

- 사용자 요청: 창 전환 버튼이 한 번 나타난 뒤 닫히는 문제를 고친 상태로 유지하면서, PDF 리더에 형광펜·자유 펜·텍스트 상자·영역 드래그 텍스트 복사와 필요한 저장·확대 기능을 함께 구현한다.
- 창 전환기 확인: 앞선 `3cfd835`의 빈 목록 자동 닫기 제거가 새 운영 번들에도 포함됐다. NAS에서 `verify:window-manager`의 MRU·persistent toggle·레이어·순환·전체화면 우선순위 검사가 다시 통과했다. 창이 없어도 같은 버튼 재클릭, Esc, 바깥 클릭 또는 실제 창 선택 전까지 패널과 `aria-pressed` 상태가 유지된다.
- PDF 작업공간: 기존 FileViewer의 PDF 화면을 `PdfWorkspace`로 분리했다. 선택, 형광펜, 자유 펜, 텍스트 상자, 서식 유지 복사, 일반 텍스트 복사, 주석 지우기, 실행 취소·다시 실행, 저장, 서버 주석 다시 불러오기, 인쇄, PDF 전용 확대·축소·원래 크기를 제공한다. `Ctrl+휠`, `Ctrl++/-/0`은 브라우저 페이지가 아니라 활성 PDF만 확대하고 `Ctrl+S`, `Ctrl+Z/Y`, `Ctrl+P`를 처리한다.
- 영역 복사: react-pdf 텍스트 레이어의 각 span 위치를 드래그 영역과 교차시킨 뒤 세로 위치로 줄을 묶고, 글자 폭 중앙값과 좌우 간격으로 공백과 상대 들여쓰기를 추론한다. `서식 유지 복사`는 그 간격과 들여쓰기를 보존하고 `일반 텍스트 복사`는 불필요한 들여쓰기와 연속 공백을 제거한다. 형광펜도 여러 줄을 하나의 큰 사각형으로 덮지 않고 실제 텍스트 span에 맞춘다. PDF 자체에 논리적 문단·탭 정보가 없을 수 있으므로 결과를 원문 완전 복원으로 표시하지 않는다. 스캔 PDF에서 텍스트 레이어가 없으면 OCR 필요 안내를 표시한다.
- 저장과 보안: 주석은 원본 PDF를 덮어쓰지 않는 계정별 sidecar JSON으로 저장된다. 서버는 로그인 계정의 사용자 root와 실제 `.pdf` 파일을 기존 `getValidatedPath`로 다시 검증한다. 좌표와 색·불투명도·텍스트·개수·크기를 정규화하고 파일당 5,000개, 2MB 한도를 둔다. expected revision이 다르면 409로 덮어쓰기를 중단한다. 저장 중 새 입력은 큐에 넣어 최신 변경까지 연속 저장한다. 파일 이름이 바뀌어도 같은 filesystem identity면 주석을 찾는다. 저장 디렉터리는 0700, 파일은 0600이며 임시 파일을 쓴 뒤 rename한다.
- AI 경계: 좌표 grounding이 없는 AI가 페이지 위치를 추측해 주석을 만드는 것은 안전하지 않아 `/file/pdf-annotations`는 `editor-ui` 경계로 명시했다. 생산 REST 라우트 분류 gate에서 누락으로 취급하지 않되 AI 도구로 직접 노출하지 않는다.
- 검증: 로컬 PDF 저장/충돌/이동 2개와 AI 카탈로그 6개가 통과했다. PDF 전용 verifier가 도구·텍스트 공백/들여쓰기·형광펜 clipping·역방향 드래그·확대·저장 큐를 검사했고 대상 ESLint와 production build가 성공했다. NAS Linux 전체 backend 95/95, `verify:window-manager`, `verify:pdf-editor`, production build, react-pdf 9.2.1/PDF.js API+Worker 4.8.69 검사가 통과했다.
- 배포: 코드 커밋 `5499eb5`, `93f7659`를 GitHub와 NAS 활성 브랜치에 fast-forward했다. 운영 nginx와 NAS build가 모두 `main.58dd7647.js`를 가리키며 SHA-256이 일치한다. `ssh`, `tailscaled`, `nginx`, `docker`, `cloudflared` active, PM2 `msp-backend` online/save, 내부 3030·공개 HTTPS 200, 무인증 주석 API 401, NAS checkout clean을 확인했다.
- 기록: `NAS_PROJECT_LOG.xlsx`의 Request_Archive, Patch_Log, Feature_Index, Relation_Map, Code_Map, Do_Not_Break, API_Routes, Data_Files, Generated_Check를 artifact-tool로 갱신했다. 기존 15개 시트·기존 값·수식·순서 보존과 정확한 행 증가를 baseline 비교로 확인했고 수식 오류 0건, 새 한국어 문자 깨짐 없음, 변경 범위 렌더를 확인했다.
- 남은 한계: 저장된 주석은 NAS 플랫폼에서 PDF를 다시 열 때 복원되지만 원본 PDF 바이트에 삽입되지는 않으며 현재 인쇄도 원본 PDF를 인쇄한다. 스캔 PDF OCR과 주석이 포함된 PDF 내보내기/인쇄는 별도 기능이다. 현재 브라우저에 로그인된 NAS 세션이 없어 실제 사용자 PDF에서 마우스로 주석을 그리고 저장 후 재열기까지의 인증 후 화면 검증은 이번 턴에 수행하지 못했다.

## 2026-09-07 NAS 웹 전역 UI 디자인 시스템 리팩터링

- 사용자 요청: NAS 웹의 둥근 버튼·카드 중심 표현을 줄이고, 심플하지만 기능과 상태를 분명히 구분하는 세련된 UI로 전체를 통일한다. 앞으로 추가되는 버튼과 앱도 같은 기준을 자동으로 따르게 한다.
- 확인 원인: `CustomThemeProvider`가 이미 전역 테마를 제공하는데 `AppContent`가 별도 `ThemeProvider/createTheme`를 다시 중첩해 일부 규격을 덮고 있었다. 전역은 8px인데 화면별 `sx`는 8~20px 모서리, 큰 그림자, hover `translateY`를 개별 사용해 플랫폼·문서·설정·팝업이 서로 다른 제품처럼 보였다. 설정이 제공하던 `ocean` 값도 실제 ThemeContext에 없었다.
- 구현: `ThemeContext`를 단일 전역 기준으로 만들고 라이트·다크·오션 테마에 버튼·입력·메뉴·목록 4px, 창·대화상자 6px 계열, 1px 경계, 낮은 그림자, 120ms 색/경계 변화, `focus-visible`을 적용했다. App의 중복 테마를 제거했다. 플랫폼·상단바·로그인·AI·문서 변환·문서 작업대·설정·서버 자원·NAS/전역 앱 창의 큰 모서리와 움직이는 호버를 정리했다. 상태 점·아바타·진행률·모바일 빠른 작업은 의미가 있어 원형을 유지한다.
- 새 기능 규칙: `docs/NAS_UI_DESIGN_SYSTEM.md`가 시각 원칙과 검수표를 설명하고 코드의 권위 기준은 `frontend/src/contexts/ThemeContext.js`다. 새 버튼은 기본 MUI Button을 우선하며 개별 `borderRadius`, 강한 `boxShadow`, `transform`을 다시 만들지 않는다. 선택·경고·연결 상태는 색만 쓰지 않고 테두리·텍스트를 함께 사용한다.
- 검증·배포: 로컬과 NAS production build가 성공했고 react-pdf 9.2.1/PDF.js API+Worker 4.8.69 gate를 통과했다. 커밋 `bb6fd82`를 GitHub와 NAS 활성 브랜치에 반영했으며 NAS build, `/var/www/html`, 공개 index가 모두 `main.3e5141bb.js`를 가리킨다. 공개 로그인 화면을 실제 렌더링해 버튼·입력·카드 배치와 대비를 확인했다. 내부 3030/공개 HTTPS 200, 필수 서비스 6개 active, PM2 `msp-backend` online/save, NAS checkout clean이다.
- 기록: `NAS_PROJECT_LOG.xlsx`에 `WEB-UI-DESIGN-SYSTEM`, 관계 5개, 코드 매핑 14개, `DNB-WEB-UI-SYSTEM-144`, 요청 원문과 패치 이력을 추가했다. artifact-tool 재검사에서 수식 오류 0건이며 새 행 줄바꿈·높이를 렌더 확인했다.
- 검증 경계: 만료된 웹 세션 때문에 공개 사이트의 인증 후 모든 앱 화면을 이번 턴에 순회하지는 않았다. 인증 전 로그인 화면과 로컬 빌드, 주요 화면 코드, 서버 배포본은 확인했다. 사용자 피드백에서 특정 앱의 밀도나 대비가 불편하면 전역 기준을 깨는 임시 스타일 대신 공통 토큰 또는 명시적 예외로 조정한다.

## 2026-09-07 PDF 주석과 영역 텍스트 복사 가능성 질문

- 요청: PDF만 먼저 형광펜·펜·텍스트 상자 삽입, 버튼 선택 후 영역 드래그로 띄어쓰기/들여쓰기를 분석한 복사 또는 일반 텍스트 복사가 가능한지 확인한다. 이번 요청은 가능성 질문이며 구현/배포하지 않았다.
- 확인: 현재 NAS FileViewer와 공통 FilePreviewSurface는 react-pdf/PDF.js 기반이다. Mozilla PDF.js 공식 viewer/주석 회귀 코드에는 FreeText/Ink/Highlight 편집이 있고, Tesseract 공식 문서는 단어별 bounding box/confidence/text가 있는 TSV와 hOCR 출력을 제공한다. 기존 react-pdf 페이지에 편집 도구가 자동으로 연결되는 것은 아니므로 별도 통합·저장 검증이 필요하다.
- 제안: 주석 저장과 영역 복사는 별도 기능으로 설계한다. 텍스트 PDF는 글자 위치와 줄 정보를 먼저 추출하고 스캔 PDF는 선택 영역만 OCR한다. 일반 텍스트/줄바꿈·들여쓰기 유지 복사를 나누고 복사 전 미리보기를 제공한다. PDF는 원래 탭·문단·읽기 순서가 없을 수 있고 스캔 OCR 오류도 있어 모든 문서의 원본 띄어쓰기·들여쓰기 완전 복원을 보장하지 않는다.
- 안전/후속: 좌표는 PDF 페이지 기준으로 저장해 확대/회전 시 유지하고 원본 보존·다른 이름 저장·실행 취소·계정 쓰기 권한·동시 저장 충돌을 검증한다. NAS 저사양을 고려해 OCR은 선택 영역/명시적 실행/제한 동시 작업으로 설계하며 OpenAI API는 기본 경로에 필요하지 않다. 구현 요청 후 상세 설계와 workbook 관련 행을 갱신한다.
- 참조: https://github.com/mozilla/pdf.js/blob/master/web/viewer.html ; https://github.com/mozilla/pdf.js/blob/master/test/integration/annotation_spec.mjs ; https://github.com/tesseract-ocr/tesseract/blob/main/doc/tesseract.1.asc

## 2026-09-07 NAS Drive 1.11.4 재실행 복구

- 요청: 다시 다운로드해 설치하면 로그인/웹 열기 오류와 트레이 미표시·재실행 무반응을 복구할 수 있도록 수정한다.
- 확인 원인: 기존 background는 mutex가 있으면 UI 응답 없이 refresh 신호만 보내 종료했다. foreground 복구는 같은 EXE의 트레이까지 일괄 종료했다. tray의 웹 열기는 같은 UI loop에서 picker를 띄우고 WinForms 텍스트 설정을 재초기화했다. 현재 PC launcher는 1.10.31.0, Agent는 별도 자동 업데이트 상태였다. 다른 PC의 직접 장애 원인은 아직 재현하지 않았다.
- 수정: `TrayRecovery.cs`는 직렬화된 refresh/ACK를 8초 기다리고 무응답일 때 동일 설치 경로·Windows 세션·probe 이전 시작시간·정확한 --background 역할만 교체한다. mutex 생성 여부 대신 실제 소유권을 획득해 abandoned mutex도 복구한다. UI 요청은 등록된 foreground PID만 교체하며 tray 웹 선택기는 별도 프로세스로 분리한다. 계정/네트워크 검사 전 아이콘을 게시하고 startup 예외는 최대 3회 시도 후 가시 오류를 낸다. 동기화 background 확인은 임의 동일 이름 프로세스가 아니라 agent.pid를 검증한다.
- 로그인/화면: stdout/stderr 비동기 읽기로 로그인 timeout이 실제 적용되게 했다. 로컬 초기 구성 실패를 서버 전원 문제로 오표시하지 않고 401/403/네트워크 실패를 구분한다. 고DPI 최초 HWND 생성 때 줄어든 ClientSize를 그대로 확대하던 결함을 원래 설계 크기 복원으로 교정했고 다중 계정 창 검사 기준도 실제 680x700으로 갱신했다.
- 패키지: installer/Agent/package/server 메타데이터를 1.11.4로 일치시켰다. 다운로드 응답은 private,no-store 및 X-NAS-Agent-Version을 제공한다. Agent-only 자동 업데이트는 launcher를 교체하지 않으므로 이번 수정 적용에는 새 설치기로 업데이트가 필요하다.
- 검증: 격리된 Windows 프로세스에서 healthy ACK 유지, hung owner 교체, 종료 뒤 새 mutex 획득 통과. C# compile/Setup self-test/패키지 Agent self-test/Node syntax 통과. 현재 PC 기존 실행 파일을 `.codex-backups/driver-1.11.4`에 보관하고 새 파일로 교체했다. 실제 --open 이후 tray 중복 실행에서 기존 PID 유지·ACK true, 기존 계정으로 web-session→기본 브라우저 launch는 2026-09-07 01:59:12 UTC opened/attempt1이었다. 계정 정보와 사용자 파일은 변경하지 않았다.
- 검증 경계: 실제 installer 버튼·트레이 메뉴 클릭은 Windows UI 제어 도구 부재로 직접 검증하지 못했다. 생성된 실제 WinForms 미리보기는 확인했다. 브라우저 제어 도구에도 해당 기본 브라우저 탭이 없어 웹 최종 화면 확인을 launch 성공과 구별한다. 다른 PC 재부팅, 보안 프로그램 차단, 신규 계정 로그인, 프로필 선택 전체 흐름은 확인 필요로 보류 시트에 기록한다. 서버 다운로드 배포 결과는 아래에 후속 기록한다.
- 배포 결과: `7f5860a`를 NAS clean fast-forward 후 msp-backend restart/save했다. 설치기 SHA-256 `e9495c9861150064bc156db3d66f89ada137ae2444a642a811359e6a34d457ac`, Agent `91d34e9252991a861b801de823e50bc1480dce6bb297420f326b7fa271f06986`가 로컬/서버 일치한다. NAS Agent self-test·backend syntax 성공, 6개 서비스 active, 내부 3030/공개 HTTPS 200, 무인증 설치 다운로드 401. 현재 PC 새 launcher의 shutdown 명령 뒤 설치 경로의 관련 프로세스 0개를 확인하고 --open으로 재실행했다. 실제 로그인된 웹 다운로드 버튼을 통한 재다운로드는 미검증이며, 해당 route가 읽는 서버 dist 파일의 교체와 해시를 확인한 것이다.

## 2026-09-07 다른 PC Drive 로그인/부팅 트레이 미표시 진단

- 후속 사용자 보고: 로그인 이후 웹에서 열기는 현재 개발 PC에서도 실패한다. 현재 PC에서 NAS-Drive, NAS-Sync-Agent, NAS-Drive-Provider 프로세스 실행을 직접 확인했다. launcher 파일 버전은 1.10.31.0이다. agent exe의 18.5.0 PE 표시는 Node runtime 버전이므로 제품 버전으로 판단하지 않는다.
- 현재 PC 기록 확인: agent-health의 2026-09-07 01:42:39 UTC 상태는 up-to-date다. open-web-last의 마지막 기록은 2026-09-01 00:51:48 UTC, profile 단계 WEB_PROFILE_MISSING이다. 8월 31일 Agent 인증 실패 HTTP 403도 있으나 모두 과거 기록이며 현재 증상의 직접 원인으로 사용하지 않는다.
- 웹 열기 경로는 장치 프로필/인증정보 조회, 별도 web-session 발급, 브라우저 실행 순서다. 현재 발생 오류를 기록과 대조하기 위해 사용자에게 이 PC의 NAS 웹 열기 재시도 및 오류 문구/화면을 요청했다. 아직 새 실패를 재현하지 못했으며 코드/설정/배포 변경 없이 진단 중이다.

- 요청: 다른 PC에서 NAS 정상 상태에도 서버 연결 불가 안내가 나오고 부팅 후 트레이 아이콘이 안 보이는 이유 확인.
- 확인: installer의 FriendlyError는 `연결`을 포함한 오류를 서버 전원/인터넷 확인 안내로 바꾼다. 로그인 이후 로컬 초기 구성 실패에도 이 문구가 포함되므로 안내만으로 서버 장애를 확정할 수 없다.
- 자동 시작은 사용자별 HKCU Run에 native launcher --background를 등록한다. 연결 계정이 없어도 native tray는 실행하는 코드다. Node agent와 native tray가 분리되어 있어 아이콘 부재가 프로세스 부재를 증명하지는 않는다.
- 검증: SSH 성공, nginx/cloudflared active, NAS에서 공개 HTTPS 200. 문제 PC의 버전/실행 상태/자동 시작 등록/DNS/TLS/로그인 POST는 아직 확인하지 못했다.
- 상태: 읽기 전용 원인 조사. 코드 수정이나 배포 없음. 오류 분류 결함은 확인됐지만 문제 PC의 직접 원인과 두 증상의 인과관계는 미확정이다. 다음은 문제 PC 브라우저 NAS 로그인 가능 여부와 설치 버전, 민감정보를 제거한 오류 및 프로세스/시작프로그램 상태 확인이다. 비밀번호, config.json, 장치 token은 기록하지 않는다.

최종 갱신: 2026-09-06 — 실행형 NAS AI 에이전트 1차 도구·승인·비용 경계 구현

이 문서는 새 대화에서 NAS 프로젝트를 이어가는 AI가 가장 먼저 읽어야 하는 인계 진입점이다. 상세하고 최신인 단일 기억 저장소는 같은 폴더의 `NAS_PROJECT_LOG.xlsx`이며, 이 문서만 읽고 변경을 시작하면 안 된다.

## 새 작업의 의무 시작 순서

1. 사용자에게 정확히 `프로젝트 메모리 확인하고 시작할게.`라고 말한다.
2. `C:\Users\CHANYOUNG\Desktop\NAS_DEVELOP\NAS_PROJECT_LOG.xlsx` 하나만 열어 `Patch_Log`, `Do_Not_Break`, `Network_Config`, `Office_Viewers`, `Office_Final_Notes`, `Feature_Index`, `Relation_Map`, `Code_Map`, `API_Routes`, `Socket_Events`를 확인한다.
3. `ssh nas`로 접속하고 `/home/limchanyoung/my-service-platform`에서 `git status --short --branch`를 먼저 확인한다.
4. 기존 변경을 되돌리지 않고 관련 구조와 의존성을 읽은 뒤 수정한다. `git reset --hard`는 사용하지 않는다.
5. 구현 뒤 관련 테스트·frontend build·PM2 재시작/저장·실제 HTTP 동작을 범위에 맞게 검증한다.
6. 결과와 남은 위험을 기존 `NAS_PROJECT_LOG.xlsx`의 `Patch_Log`와 관련 시트에 추가한다. 중복 workbook을 만들지 않고 한국어를 UTF-8로 보존한다.

## 고정 환경

- Debian NAS, SSH alias `nas`, 계정 `limchanyoung`, Tailscale `100.80.39.112`
- 프로젝트 `/home/limchanyoung/my-service-platform`
- GitHub `git@github.com:CLim020924/NAS_dev.git`
- 현재 브랜치 `cleanup/git-tracking-2026-06-08`
- React frontend + Node/Express backend, backend `127.0.0.1:3030`
- systemd 필수: `ssh`, `tailscaled`, `nginx`, `docker`, `pm2-root`, `cloudflared` 모두 enabled+active
- PM2 root 프로세스 `msp-backend` online, 변경 뒤 `sudo pm2 save`
- `filemanager-nas.com`/`www`는 Cloudflare Tunnel, `upload.filemanager-nas.com`은 `1.234.92.152` DNS-only A 레코드다. 관련 작업이 아니면 DNS/nginx/Cloudflare를 변경하지 않는다.
- OnlyOffice는 Docker host 8080→container 80이며 backend `/onlyoffice`, `/cache` 프록시를 유지한다. HWP는 `/api/hwp/render` server-render-first이고 Viewer effect에서 parent dirty/window state를 반복 변경하지 않는다.

## NAS 물리 디스크 인벤토리 — 필수 유지

확인 기준: 2026-09-06. 아래 두 2TB NVMe는 서로 합쳐진 4TB pool이 아니며 각각 독립된 ext4 파일시스템 역할을 가진다.

| 물리 장치 | 모델·표기 용량 | 파티션·파일시스템 | 현재 역할 | 마운트·식별자 |
|---|---|---|---|---|
| `/dev/nvme1n1` | Seagate FireCuda 520 SSD, 2,000,398,934,016 bytes(제조사 2TB) | `p1` vfat 512MiB, `p2` ext4 약 1.8TiB, `p3` swap 약 977MiB | Debian OS, NAS backend checkout, frontend 배포, Docker, PM2, 시스템 로그 | `p1` `/boot/efi` UUID `39CE-F971`; `p2` `/` UUID `62d2e08b-5847-48df-8d99-46100465605b`; `p3` swap UUID `6825d88d-23d0-40c3-8d52-995022b77c85` |
| `/dev/nvme0n1` | Crucial CT2000P3PSSD8, 2,000,398,934,016 bytes(제조사 2TB) | `p1` ext4 약 1.8TiB | 사용자 파일, 계정 root, backup, upload/Agent 임시 저장소를 포함한 NAS 데이터 전용 | `/mnt/nas`, UUID `5d6f2c61-121b-4ce1-afdb-37d0daf49941`, fstab 옵션 `defaults,nofail` |

2026-09-06 측정값:

- 시스템 `/`: filesystem 1,966,309,933,056 bytes, 사용 165,614,030,848 bytes, 가용 1,700,737,302,528 bytes, `df` 사용률 9%.
- NAS 데이터 `/mnt/nas`: filesystem 1,967,845,998,592 bytes, 사용 87,256,711,168 bytes, 가용 1,780,552,622,080 bytes, `df` 사용률 5%.
- `/etc/fstab`은 현재 UUID가 아니라 `/dev/nvme1n1p2`, `/dev/nvme1n1p1`, `/dev/nvme0n1p1` 장치명으로 기록되어 있다. 디스크 추가·슬롯 변경 시 장치명이 바뀔 위험이 있으므로 먼저 fstab/부팅 영향과 UUID 전환 필요성을 검토하고, 확인 없이 디스크 순서나 mount를 변경하지 않는다.

인수인계 규칙:

1. 물리 디스크 추가·제거·교체, 파티션 변경, filesystem 변경, mount 위치·역할 변경이 있으면 작업 전후에 `lsblk -b -o NAME,SIZE,TYPE,FSTYPE,FSAVAIL,FSUSE%,MOUNTPOINTS,MODEL`, `df -B1`, `findmnt --fstab --evaluate`, `blkid`를 확인한다.
2. 이 인벤토리 표와 측정일을 실제 상태에 맞게 갱신하고 `NAS_PROJECT_LOG.xlsx`의 `Network_Config` 및 `Do_Not_Break`에도 변경 이유·검증·rollback 정보를 기록한다.
3. 새 디스크에는 모델, 표기/실제 bytes, 파티션, filesystem, UUID, mount, 담당 데이터, backup 여부, RAID/LVM/pool 관계를 기록한다. 장치명만 신뢰하지 않는다.
4. 기존 데이터 디스크를 format·mount 변경·pool 편입하거나 데이터를 이동하기 전에는 복구 가능한 backup과 대상 UUID를 다시 확인한다. 새 디스크가 생겼다는 이유만으로 자동 format, RAID/LVM 편입, 기존 데이터 이동을 수행하지 않는다.
5. 용량 UI와 quota 계산은 사용자 파일이 실제로 있는 `/mnt/nas` filesystem 통계를 사용한다. 시스템 `/`의 남는 용량을 NAS 사용자 할당 가능량에 합산하지 않는다.

## NAS Drive 구현 릴레이

NAS Drive는 Windows 파일 탐색기 왼쪽에 계정별 `NAS Drive - 개인`을 제공하는 OneDrive형 서비스다. 웹 파일 관리자 API·계정 root·quota·검색·공유·알림을 재사용하고, Agent가 계정 경계를 우회하지 않게 한다.

현재까지 구현된 축:

- 웹 로그인 기반 1회용 pairing, 해시 저장과 소비 처리, 사용자/장치/경로 경계
- 계정별 DPAPI 장치 token, Windows 재부팅 자동 시작, 프로그램 내 로그인·회원가입 안내·서버 폐기 우선 로그아웃
- CFAPI Explorer namespace, placeholder/hydration, 온라인 전용 기반, 실시간 상태와 NAS offline/재연결 필요 표시
- 대용량 chunk resume, SHA-256, 시작 재조정, 충돌 복사본, 랜섬웨어성 대량 변경 중지
- 휴지통, 파일 버전, 전체 시점 복원, 최근 파일, 즐겨찾기, 활동 기록
- Agent 자동 업데이트의 해시·self-test·원자 교체·rollback 및 코드서명 스크립트

## 2026-08-28 현재 기준: Windows NAS Drive 1.8.2 실제 설치 완료

아래의 1.7.x 항목은 문제 원인과 변경 역사를 보존한 기록이다. 새 작업은 반드시 이 1.8.2 상태를 현재 기준으로 삼는다.

- 실제 사용자 노트북에서 1.8.1→1.8.2 업데이트를 실행했고 설치 진행률, 완료 화면, 기본 선택된 `설치 완료 후 NAS Drive 열기`가 정상 동작했다.
- 설치 완료 뒤 PowerShell이나 브라우저가 아닌 C# WinForms `NAS Drive 로그인` 창이 열렸다. 현재 이 창은 사용자가 직접 NAS 아이디와 비밀번호를 입력할 수 있도록 열린 상태로 두었다.
- 네이티브 창에는 아이디, 비밀번호, 회원가입, 로그인 UI가 있으며 인증정보를 명령행·로그·평문 파일에 저장하지 않는다. 비밀번호는 stdin JSON으로 Agent에 한 번 전달되고 서버는 10분짜리 개인 Drive pairing token을 발급한다.
- 설치 경로는 `%LOCALAPPDATA%\Programs\NAS Drive`이며 launcher FileVersion은 `1.8.2.0`, `agent-version.txt`는 `1.8.2`다.
- 시작프로그램과 `nas-sync://` protocol은 모두 `NAS-Drive.exe`를 직접 가리킨다. 유효한 profile이면 background Agent를 하나만 시작하고, `needs-relink`이거나 유효하지 않은 profile이면 상태센터 대신 네이티브 로그인 창을 바로 연다.
- 설치·업데이트 때 정확한 NAS Drive 구형 설치물과 다운로드 잔재를 정리하지만 profile, DPAPI token, 동기화 폴더와 사용자 파일은 보존한다. 최종 확인에서 Downloads의 Setup/구형 Agent 잔재는 0개였다.
- 사용자가 본 검은 PowerShell은 `NAS-Sync-Agent\setup-wizard.ps1`을 실행하던 구형 orphan 프로세스였다. 명령행과 PID를 확인한 뒤 종료했으며 최종 확인에서 NAS 관련 PowerShell 프로세스는 0개다.
- 로그인 후 현재 tray helper 구현이 PowerShell을 내부적으로 사용할 수 있으나 hidden으로 실행되어 콘솔 창이 보이면 안 된다. 완전한 native tray 전환은 아래 남은 제품 과제로 유지한다.
- 공개 배포 Agent SHA-256은 `27b8c2ee4bcb435fe2e2904444009383169fb7cd3729b6b3e075b0ab7f323344`, Setup SHA-256은 `87c5cad8b79424b5c5ae2815e228b61ae7cb6ce1d88e233a4d6663ad033fb90f`다.
- 최종 staging은 `C:\Users\CHANYOUNG\Desktop\NAS_DEVELOP\_remote_edit\installer_live_fix_20260828`, NAS 공개 파일은 `backend/agents/dist/NAS-Drive-Setup.exe`와 `backend/agents/dist/NAS-Sync-Agent.exe`다.
- 검증은 Agent `npm run verify`, Agent pkg build, Setup `--self-test`, backend 테스트 6/6, `git diff --check`를 통과했다.

사용자 입력이 필요한 다음 E2E 경계:

1. 사용자가 현재 열린 네이티브 창에 NAS 계정 정보를 직접 입력한다. AI는 비밀번호를 대신 입력하거나 읽지 않는다.
2. 로그인 성공 후 계정별 개인 Drive pairing, Explorer 왼쪽 `NAS Drive - 개인`, 초기 동기화와 실시간 상태 표시를 확인한다.
3. Windows 재부팅 뒤 자동 시작·재연결을 확인한다.
4. 네이티브 로그아웃의 서버 token 폐기, 로컬 인증 제거, 사용자 동기화 파일 보존을 확인한다.

이 E2E가 끝날 때까지 로그인·Explorer 동기화·재부팅 검증까지 완료됐다고 기록하지 않는다. 이 작업과 무관한 Cloudflare/DNS/nginx/OnlyOffice/HWP 설정은 변경하지 않는다.

## 2026-08-28 완료·배포: 전용 GUI 설치 관리자

사용자 문제: 기존 다운로드 EXE는 관리자 확인 뒤 창이 사라지고, 진행률·완료 여부가 없으며 재실행 때 검은 창이 여러 개 생겼다.

구현·NAS 공개 배포한 해법:

- C# WinForms `NAS Drive Setup`을 Agent와 분리
- `%LOCALAPPDATA%\Programs\NAS Drive`에 CurrentUser 설치하고 manifest는 `asInvoker`; 이 경로에서는 관리자 권한이 필요 없다.
- 첫 설치, 구버전 업데이트, 동일 버전, 같은 버전 손상 복구, 더 최신 설치본의 다운그레이드 차단을 분리한다.
- 설치/업데이트 단계별 progress bar, 상태 문구, 완료 버튼, 기본 체크된 `설치 완료 후 NAS Drive 열기`를 제공한다.
- 설치창 single-instance mutex, 정확한 설치 Agent 종료, 내장 Agent `--self-test`, SHA-256 검증, `.new`/`.previous` 교체와 실패 rollback을 사용한다.
- 기존 계정 profile, DPAPI token, 동기화 폴더와 사용자 파일을 삭제하지 않는다.
- pairing 파일명 `NAS-Drive-Setup_pair_....exe`에서 token을 읽어 설치 완료 뒤 Agent에 전달한다.
- backend `/api/devices/agent/windows`는 인증·pairing owner/만료 검사를 유지하며 `NAS-Drive-Setup.exe`를 raw Agent보다 우선 제공한다.
- Agent profile 생성의 잘못된 `getProfiles(config)` 참조를 `getProfiles(currentConfig)`로 수정했다.

최종 산출물과 검증:

- 최종 staging: `C:\Users\CHANYOUNG\Desktop\NAS_DEVELOP\_remote_edit\installer_live_fix_20260828`
- NAS Setup EXE: `/home/limchanyoung/my-service-platform/backend/agents/dist/NAS-Drive-Setup.exe`
- 버전 `1.7.1.0`, SHA-256 `97FD87083B4F96F5DDD071AC6C10BA64D4548441EF775429B47D5CFB0DF97699`
- Setup `--self-test` exit 0, Agent source/pkg self-test 통과, `asInvoker` 확인
- 실제 Windows에서 1초 내 `NAS Drive 설치` 창과 window handle을 확인했다.
- 공개 Chrome에서 `PC 연동` 첫 클릭이 PowerShell/외부 protocol을 호출하지 않고 설치 dialog를 표시하며, 실제 다운로드 파일의 ProductName=`NAS Drive`, FileDescription=`NAS Drive Setup`, FileVersion=`1.7.1.0`과 서버 SHA-256 일치를 확인했다.
- frontend `main.d44426e1.js`를 `/var/www/html`에 배포했고 backend 테스트 6/6, PM2 online/save, 필수 systemd 6개 enabled+active, 내부·공개 HTTP 200을 확인했다.
- Authenticode는 `NotSigned`다. 공인 인증서 서명 전 SmartScreen 신뢰 배포 완료라고 말하지 않는다.

과거 운영 실패의 정확한 원인과 현재 규칙:

- `PATCH-WIN-INSTALLER-012`는 로컬 완료·NAS 배포 대기였는데 플랫폼이 이를 완료 기능으로 취급했다. 운영 `dist`에는 Setup이 없어서 raw pkg Node Agent가 다운로드됐다.
- 플랫폼 첫 클릭이 즉시 `nas-sync://`를 호출했고 기존 레지스트리가 `powershell.exe Start-Process`였으므로 Windows가 PowerShell 열기 확인을 표시했다.
- 이제 첫 클릭은 Setup 안내만 연다. 사용자가 명시적으로 `이미 설치됨 · 이 계정 연결`을 눌렀을 때만 protocol을 호출한다.
- Setup은 자신을 `%LOCALAPPDATA%\Programs\NAS Drive\NAS-Drive.exe` launcher로 설치하고 protocol/startup/바로가기를 PowerShell 없이 직접 launcher에 등록한다.
- 이 1.7.1 당시 규칙은 1.8.2에서 대체됐다. 현재 Setup을 한 번 실행하면 기존 PowerShell registry가 launcher 직접 실행으로 교체되고, 업데이트는 profile, DPAPI token, sync folder와 사용자 파일을 보존한다.
- raw `NAS-Sync-Agent.exe`를 사용자 다운로드로 되돌리지 말고, 첫 클릭 protocol 자동 호출도 다시 넣지 않는다. 상세 절대 규칙은 workbook `DNB-WIN-INSTALLER-DEPLOY-PROTOCOL`을 따른다.

## 아직 남은 제품 과제

- 공인 Authenticode 인증서 서명과 SmartScreen/Defender 배포 게이트
- hidden PowerShell tray helper를 완전한 native tray 프로세스로 교체
- 실제 계정 로그인·Explorer 개인 Drive·재부팅 유지·서버 폐기 로그아웃 E2E
- 두 Windows PC 동시 편집/삭제/이동 충돌 E2E
- 100MB 이상 전송 중 NAS 전원 단절·네트워크 단절·재부팅 뒤 resume E2E
- 파일별 온라인 전용/항상 로컬/공간 확보 정책의 사용자 제어 완성
- 바탕 화면·문서·사진 Known Folder 보호는 명시적 opt-in과 원복 계획 뒤 구현
- 수십만 파일 성능·개인정보 제거 진단 내보내기
- 별도 디스크/외부 위치 서버 백업과 재해 복구 훈련

위 과제의 정확한 상태와 Do-Not-Break ID는 반드시 workbook의 최신 행을 기준으로 판단한다.

## 2026-08-28 완료: 다중 업로드·OnlyOffice 연속 열기 회귀 수정

운영 사이트에서 두 문제를 직접 재현해 수정·배포·회귀 검증까지 완료했다.

- 다중 파일 드롭: `frontend/src/components/NAS.js`의 `collectDroppedUploadItems`가 첫 엔트리 탐색을 `await`한 뒤 다음 `DataTransferItem.webkitGetAsEntry()`를 호출한다. Chrome의 drop data store 유효 구간을 벗어나 두 번째 이후가 `null`이 되므로 표시 개수와 달리 첫 파일만 업로드된다. 모든 엔트리를 첫 `await` 전에 동기식 snapshot하고, 일반 파일 드롭은 `DataTransfer.files`를 signature로 누락 보완한다.
- 프레젠테이션 A를 닫고 B 열기: `/onlyoffice/web-apps/apps/presentationeditor/main/index.html`이 `Location: /9.3.1-.../web-apps/...`로 리디렉션되고 backend proxy가 이를 그대로 전달한다. `/onlyoffice`가 빠진 경로는 React fallback이 NAS SPA HTML을 반환하므로 OnlyOffice iframe 안에 NAS 메인화면이 표시된다.
- 서버 수정 원칙: `/onlyoffice` proxy 응답의 동일 OnlyOffice origin `Location`만 `/onlyoffice/...`로 다시 쓴다. `/cache/...`는 기존 proxy를 유지하며, root version 경로 전체를 nginx에서 광범위하게 proxy하지 않는다.
- 문서 수정 충돌 방어: `/onlyoffice/access`가 경로+파일 크기+mtime 기반 `documentKey`를 반환한다. `FileViewer`는 이전 access 요청을 Abort하고, open window별 React key/editor id를 분리한다. 닫을 때 실제 dirty인 문서만 forceSave하고 editor를 파기하며, 저장은 고정 2.5초 타이머가 아니라 document clean event 또는 10초 실패 경계로 판단한다.
- 다중 드롭 로직을 `frontend/src/components/NAS/uploadDropCollector.js`로 분리하고 회귀 테스트를 추가했다. 모든 entry를 첫 await 전에 snapshot하며 일반 파일 entry 실패는 `DataTransfer.files`로 중복 없이 보완한다.

완료 검증:

1. `uploadDropCollector.test.js` 2/2 통과: 과거처럼 첫 비동기 yield 뒤 handle이 무효화되는 3파일 케이스와 개별 entry 실패 fallback.
2. backend officeAccess/fileVersioning/storageQuota 테스트 통과, frontend production build 성공(기존 lint warning만 존재), `git diff --check` 통과.
3. 공개 `/onlyoffice/web-apps/apps/presentationeditor/main/index.html`의 첫 302 Location이 `/onlyoffice/9.3.1-...`를 유지하고 최종 200 `text/html`인 것을 확인했다.
4. 로그인 브라우저에서 PPTX A→닫기→B 열기, 새로고침→C 열기 모두 OnlyOffice editor가 표시되고 iframe 내부 NAS SPA와 수정 오류가 재발하지 않았다. Add Slide 등 편집 UI도 활성 상태였다.
5. PM2 `msp-backend` online/save, 필수 systemd 6개 enabled+active, 내부 3030과 공개 도메인 200을 확인했다.

남은 권장 회귀: 실제 파일을 변경하는 PPTX/DOCX/XLSX 저장·재열기와 브라우저 picker/물리적 drag 3파일 E2E는 테스트용 파일 업로드/수정 승인을 받은 유지보수 창에서 수행한다. signed Office token, atomic callback save, `/cache` proxy, HWP dirty effect 규칙은 계속 유지한다.

### 같은 날 후속 수정: 공개 빌드 미반영과 업로드 Network Error

사용자가 `TransferContext.js 청크/순차 업로드 실패`, `/api/file net::ERR_FAILED`, `Network Error`를 보고했다. 콘솔은 예전 `main.c04be9a2.js`를 가리켰다.

- 실제 원인 1: `npm run build`는 `frontend/build`를 갱신했지만 backend 설정 `FRONTEND_BUILD_PATH=/var/www/html`을 사용한다. `/var/www/html`에 복사하지 않아 localhost 3030과 공개 도메인이 계속 구버전 bundle을 제공했다.
- 실제 원인 2: 배포 중 PM2 재시작 순간 cloudflared에 `dial tcp 127.0.0.1:3030: connect: connection refused`가 기록됐고, 이때 `/api/file`은 HTTP 상태 없이 `ERR_FAILED`가 됐다.
- 수정: 새 build를 기존 hashed asset 삭제 없이 `/var/www/html`에 반영했다. `frontend/build`, localhost 3030, 공개 도메인, 실제 Chrome이 모두 `main.c7441720.js`를 사용함을 확인했다.
- 복원력: `frontend/src/contexts/TransferContext.js`의 작은 파일 `/api/file` 업로드에 응답 없음 또는 408/425/429/502/503/504일 때 최대 4회 지수 backoff 자동 재시도와 `네트워크 재연결 중` 상태를 추가했다. 취소·일시중지·인증/권한 오류는 재시도하지 않는다.
- 검증: production build 성공(기존 lint warning만 존재), diff check 통과, PM2 online, cloudflared/nginx/pm2-root active, 내부 3030 200, 공개 index 새 hash 확인.

절대 규칙: frontend 작업은 build 성공만으로 배포 완료가 아니다. `FRONTEND_BUILD_PATH`를 확인하고 `/var/www/html` 반영 후 내부·공개 index의 main bundle hash가 같아야 완료다. 배포 중 backend 재시작은 진행 중 업로드를 끊을 수 있으므로 가능한 무중단 방식 또는 고지된 유지보수 시점을 사용한다.

## 2026-08-28 완료: Windows 탐색기 11개 드롭·업로드 연결 복구·키보드 선택

사용자가 Windows 파일 탐색기에서 11개 파일을 동시에 선택해 NAS 웹 화면에 드롭했을 때 `/api/file net::ERR_FAILED`와 WebSocket 조기 종료가 함께 나타난 사례를 실제 운영 경로 기준으로 보완했다.

- 다중 드롭 수집은 모든 `DataTransferItem.webkitGetAsEntry()` handle을 첫 `await` 전에 snapshot한다. Windows 탐색기 11파일을 모사한 회귀 테스트를 추가해 11/11개와 순서를 고정 검증한다.
- 공개 `https://filemanager-nas.com/api/file`에 격리된 UTF-8 파일 11개를 동일 업로드 세션으로 연속 전송했고 11/11 저장을 목록 API로 확인했다. 시험 파일은 검증 후 계정 휴지통으로 이동했으며 30일 내 복원 가능하다.
- 작은 파일 전송은 응답 없음·408/425/429/502/503/504에 4회 지수 backoff한다. 반복 실패 뒤 작업을 사라지는 실패로 처리하지 않고 `NAS 연결 대기 · 15초 후 자동 재시도`로 명확히 전환하며, 같은 파일 인덱스부터 자동 재개한다. 사용자의 일시정지·취소는 재연결 timer도 중지한다.
- 다중 작업의 저장된 resume percent가 파일 하나 완료 때마다 100으로 기록되던 오류를 전체 bytes/파일 수 비율로 수정했다.
- 파일 선택은 Windows Explorer 방식으로 통합했다: Shift+클릭 및 Shift+방향키 범위 선택, Ctrl+클릭 개별 토글, Ctrl+방향키는 선택을 보존한 포커스 이동, Space 토글, Ctrl+A, Home/End, Enter, F2, Delete, Esc. 키보드 포커스에는 별도 outline과 `aria-selected`를 제공한다.
- 기존 Delete 전역 처리기가 두 개라 확인창/요청이 중복될 가능성을 제거하고 단일 shortcut 경로만 사용한다. Dialog/Menu/텍스트·Monaco·Office 편집기에서는 파일 단축키가 작동하지 않는다. Escape가 MUI에서 소비되지 않도록 capture 단계에서 처리한다.

검증:

1. Jest 2 suites, 7 tests 통과. 11개 Windows Explorer drop snapshot, entry fallback, Shift/Ctrl/방향키/Space 선택 모델 포함.
2. frontend production build 성공(기존 lint warning만 존재), `git diff --check` 통과.
3. 실제 로그인 브라우저에서 13개 항목 기준 Shift 범위 5개, Shift+방향키 6개, Ctrl+A 13개, Esc 0개, Ctrl+방향키 선택 유지, Space 추가 선택을 확인했고 console error가 없었다.
4. 운영 build, localhost 3030, 공개 도메인이 모두 `main.ee54b98c.js`를 제공한다. PM2는 재시작하지 않고 계속 online이며 필수 systemd 6개는 enabled+active, 최근 cloudflared 오류 없음.

남은 정확한 한계: Chrome의 ChatGPT 브라우저 확장 프로그램에서 `Allow access to file URLs`가 꺼져 자동 file chooser의 로컬 파일 주입이 `Not allowed`로 차단됐다. 따라서 물리적 Windows Explorer 드래그 자체는 사용자가 실제 PC에서 한 번 재시험해야 한다. 이 권한을 켠 유지보수 환경에서는 동일 11개 chooser E2E를 추가할 수 있다. 이 제한과 별개로 공개 API 11/11 및 드롭 수집 11/11 회귀는 통과했다.

## 2026-08-28 완료: 업로드 중 거짓 연결 끊김·multipart boundary·409 오분류

사용자가 11파일 업로드 재시험에서 `/api/file net::ERR_FAILED`, `NAS 연결이 끊겨 업로드 자동 재연결을 대기합니다`, HTTP 409, `chrome-extension://aggiiclaiamajehmlfpkjmlbadmkledi/... direction` 오류를 함께 보고했다.

- `TransferContext.js`가 브라우저 `FormData` 요청에 `Content-Type: multipart/form-data`를 직접 지정하고 있었다. 이 방식은 브라우저/Axios가 만들어야 하는 multipart boundary를 누락·불일치시킬 수 있으므로 작은 파일 `/api/file`과 청크 `/api/file/chunk` 모두 수동 Content-Type을 제거했다. `x-upload-session`, `x-upload-id`, `x-chunk-index`, `x-start-byte` 같은 custom header만 보낸다.
- 기존 `isCanceledError`는 HTTP status가 409이면 응답 본문과 무관하게 모두 취소로 처리했다. backend에는 `UPLOAD_CANCELED` 외에도 같은 이름 폴더 등 일반 conflict 409가 있으므로 잘못된 분류다. 이제 Axios `ERR_CANCELED`/`CanceledError`, 정확한 message `UPLOAD_CANCELED`, 또는 서버 response `error`/`code`가 정확히 `UPLOAD_CANCELED`인 경우만 취소다.
- 응답 없는 Network Error와 408/425/429/502/503/504만 재연결 대상으로 유지한다. 401/403/일반 409는 자동 재연결 루프에 넣지 않고 실제 오류로 표시한다.
- `chrome-extension://...` content script의 `direction` TypeError는 NAS React bundle이 아니라 설치된 Chrome 확장 프로그램 코드다. 같은 콘솔에 표시되더라도 API 실패와 분리해서 판단한다.
- 순수 정책은 `frontend/src/contexts/uploadRequestPolicy.js`로 분리했고 `uploadRequestPolicy.test.js`에서 boundary 헤더 금지, 정확한 409 취소 판정, transient status를 회귀 고정한다.

검증:

1. uploadRequestPolicy, 11파일 drop collector, 파일 선택 모델 Jest 3 suites 10 tests 통과.
2. frontend production build 성공 후 실제 `/var/www/html`에 배포. build/local/public index와 로그인 Chrome 모두 `main.28d22a85.js`를 로드한다.
3. Windows PC에서 공개 `https://filemanager-nas.com/api/file`로 한글 시험 파일 11개를 순차 multipart 전송해 11/11 HTTP 200, 목록 11/11을 확인했다. 시험 파일은 모두 30일 휴지통으로 이동했다.
4. 로그인 Chrome의 새 운영 bundle에서 NAS 코드 console error 0, PM2 online, 필수 systemd enabled+active, 내부·공개 HTTP 200.

절대 규칙: 브라우저 FormData의 multipart `Content-Type`을 직접 지정하지 않는다. HTTP 409 자체를 취소 신호로 사용하지 않는다. 사용자가 기존 탭에서 구 bundle을 계속 쓰는 경우 한 번 새로고침한 뒤 물리 Windows Explorer 11파일 drag를 최종 확인한다.

## 2026-08-28 완료: NAS Drive 1.9.8 설치·백그라운드·탐색기 진입 안정화

Windows 노트북에 실제 설치·업데이트하고 종료/재실행/시작 프로그램 복구까지 검증했다.

- 현재 배포·설치 버전은 `NAS Drive 1.9.8.0`, Agent `1.9.8`, Provider marker `1.2.2`다.
- 설치 완료 후 열기, 버전별 설치/업데이트/동일 버전 안내, 진행률과 완료 버튼을 실제 UI로 확인했다.
- launcher는 `%LOCALAPPDATA%\Programs\NAS Drive\NAS-Drive.exe --background`로 HKCU Run에 등록된다. UI 창을 닫아도 launcher, `NAS-Sync-Agent.exe --background`, `NAS-Drive-Provider.exe serve ...`는 계속 실행되고 지속적인 PowerShell 창/프로세스는 없다.
- 시작 프로그램 명령을 재부팅 상황처럼 직접 재실행했을 때 launcher, Agent, Provider가 모두 복구되고 `agent-health.json`이 `up-to-date`, `needsRelink=false`로 돌아오는 것을 확인했다.
- `registerPersonalDrive`가 CFAPI 등록만 하고 Provider serve 프로세스를 보장하지 않던 문제를 수정해 `ensurePersonalDriveProvider(profile, root)`를 항상 호출한다. stale PID는 실제 실행 파일·명령행·root 일치를 확인한 뒤에만 유효하게 취급한다.
- Provider를 .NET 8 self-contained win-x64로 실제 재빌드했다. Explorer 등록값은 Microsoft cloud storage namespace 지침에 맞춰 `InProcServer32`, `ShellFolder`, `TargetFolderPath`, `DefaultIcon`, `Desktop\NameSpace`, `Desktop\NameSpace_41040327`를 구성하며 경로 값은 ExpandString을 사용한다.
- 현재 Windows 11 build `10.0.26200`에서는 위 공식 namespace registry를 적용해도 Gallery 아래 OneDrive와 같은 독립 최상위 항목이 나타나지 않았다. 이 상태를 완료라고 과장하지 않는다.
- 실제 동작 가능한 대안으로 개인 동기화 루트 `NAS Drive - <계정>`을 Explorer Home에 자동 pin한다. 로그인/등록 성공 때 `pintohome`, 로그아웃 때 `unpinfromhome`을 hidden STA PowerShell로 실행하며 영구 PowerShell 프로세스는 남기지 않는다. 실제 Explorer 왼쪽 목록에서 NAS Drive 항목과 클릭 가능한 실제 폴더 진입을 확인했다.
- 대시보드는 로그인 뒤 비밀번호 입력 UI를 남기지 않고 계정 표시명·ID, 최신 상태, 저장 위치, 연결 계정 수, NAS Drive 열기, 웹에서 관리, 로그아웃을 보여준다. 비밀번호는 relay/workbook/코드/자동화에 저장하지 않는다.

최종 검증:

1. 설치 후 자동 열림, 닫기 뒤 백그라운드 유지, 설치 EXE 재실행, HKCU Run 기반 복구를 실제 Windows에서 확인했다.
2. launcher/Agent/Provider 실행, Provider root·device·sync-root 명령행, `up-to-date` health, 시작 등록 경로를 확인했다.
3. backend tests 6/6, Agent/Setup self-test, provider publish, `git diff --check` 통과.
4. NAS의 `ssh`, `tailscaled`, `nginx`, `docker`, `pm2-root`, `cloudflared`는 enabled+active, `msp-backend` online, 내부 3030과 공개 도메인은 HTTP 200이다.

남은 핵심 한계와 과제:

- OneDrive처럼 Gallery 아래 독립된 최상위 Explorer namespace와 파일별 상태 아이콘/우클릭 shell command를 완성하려면 현재 Windows 11 build에서 동작하는 서명된 native shell integration을 별도로 구현·검증해야 한다. 현재 보장 범위는 Explorer Home pin + 실제 CFAPI 동기화 루트다.
- 공인 Authenticode 서명과 SmartScreen 신뢰, native tray로 PowerShell helper 완전 제거, 두 PC 충돌·대용량 단절 복구·온라인 전용/항상 로컬 정책 E2E는 계속 남아 있다.
- 사용자가 채팅에 입력한 비밀번호는 어떤 프로젝트 파일에도 기록하지 않는다. 노출된 비밀번호는 사용자가 교체해야 한다.

## 2026-08-28 완료: NAS Drive 1.9.15 브랜드 로고와 Explorer 식별성

사용자가 선택한 2번 시안(파란 구름 아래 두 개의 NAS bay, 외곽 투명)을 Windows NAS Drive의 공통 브랜드 표식으로 적용했다.

- 원본 벡터/투명 PNG/멀티사이즈 ICO는 `C:\Users\CHANYOUNG\Desktop\NAS_DEVELOP\brand-assets`에 있다. 최종 ICO SHA-256은 `3D305B889728792973C836D41D84D51231FF4E62F1771E813A295B3C96332C07`이다.
- Setup EXE는 빌드 시 ICO를 내장한다. 설치 launcher/바탕화면 바로가기, 트레이, Explorer namespace `DefaultIcon`, 실제 개인 Drive 루트가 모두 같은 표식을 사용한다.
- 개인 Drive 루트에는 마커가 있는 UTF-16LE `desktop.ini`만 생성하고 Hidden+System, 루트는 ReadOnly 속성을 적용한다. 이 파일은 로컬 Windows 표시 메타데이터이므로 root-level `desktop.ini`만 업로드·삭제·초기 scan·offline reconcile·placeholder manifest·watcher에서 제외한다. 하위 폴더나 사용자가 만든 다른 `desktop.ini`는 건드리지 않는다.
- 업데이트된 Agent가 이미 설치 경로에서 실행될 때도 내장 ICO의 고정 SHA-256을 검증해 오래된 설치 아이콘을 교체한다. 아이콘이 다른 경우 self-test가 실패하므로 잘못된 브랜드 자산을 배포하지 않는다.
- 기존 관리 `desktop.ini`를 갱신할 때 Hidden/System 속성을 먼저 해제하고, 관리 마커가 없는 사용자 파일이면 덮어쓰거나 삭제하지 않는다.
- Windows `pintohome`은 이미 고정된 항목에서 토글처럼 동작할 수 있다. Quick Access CLSID `{679F85CB-0220-4080-B29B-5540CC05AAB6}`의 실제 항목 경로를 먼저 조회해 없을 때만 고정하고, 로그아웃 때는 있을 때만 해제한다. PowerShell 변수는 읽기 전용 `$HOME`과 충돌하지 않도록 `$quickAccessFolder` 같은 전용 이름을 사용한다.
- Provider `DefaultIcon`은 `NAS-Drive-Provider.exe` 자체가 아니라 같은 설치 폴더의 `nas-drive.ico`를 우선 참조한다.

최종 배포·설치 기준:

- Setup/launcher `1.9.15.0`, Agent `1.9.15`, Provider marker `1.2.3`.
- 공개 Agent SHA-256 `29EEC387AA64350C6569C9ACEE77D4A9865FEE547DCDECB90522445099AE60AE`.
- 공개 Setup SHA-256 `9BE39D69050CB08428AC8262BC7CB284B4942990F77146DAA39CC320B62D8258`.
- 실제 노트북 설치 경로의 Agent/launcher/ICO 해시가 빌드·NAS 공개 파일과 일치한다.
- 실제 Explorer 왼쪽 `NAS Drive - cmoeoffice`가 파란 구름 NAS 아이콘으로 표시되고 클릭 가능한 실제 CFAPI 폴더로 열린다.
- Agent/Provider를 두 번 연속 종료·재시작한 뒤에도 Quick Access pinned count가 1로 유지되고 health는 `up-to-date`, launcher/Agent/Provider 세 프로세스가 복구됐다.
- HKCU Run은 `NAS-Drive.exe --background`, 바로가기는 launcher를 가리키며 Explorer namespace `DefaultIcon`은 설치된 `nas-drive.ico,0`을 가리킨다.
- backend 테스트 6/6, Agent/Setup self-test, 내부 3030·공개 HTTPS 200, `msp-backend` online/save를 최종 확인했다.

남은 제품 한계는 변하지 않는다. 현재 보장되는 왼쪽 항목은 Explorer Home/즐겨찾기 고정이며, Gallery 아래 OneDrive와 완전히 같은 독립 최상위 namespace는 서명된 native shell integration 추가 검증이 필요하다. 공인 Authenticode/SmartScreen 신뢰와 완전 native tray도 별도 과제다.

## 2026-08-28 완료: NAS Drive 1.9.17 웹 생성 폴더의 Explorer 자동 반영

사용자가 NAS 웹 파일 관리자에서 새 폴더를 만들었지만 연결된 Windows PC에 나타나지 않는 현상을 실제 계정·실제 Explorer 창으로 재현하고 수정했다.

- 서버 변경 감지는 정상이라 새 폴더 `아마나`가 Agent manifest에 있었지만 로컬에는 없었다. Agent health와 로그는 3초마다 `0x8007018B`(cloud file access denied)를 반복했다.
- 원인은 long-running `NAS-Drive-Provider.exe serve`가 sync root에 연결된 동안 별도 `sync-placeholders` helper가 `CfCreatePlaceholders`를 호출하는 구조와 등록 정책 `CF_PLACEHOLDER_MANAGEMENT_POLICY_DEFAULT`가 충돌한 것이다. 기본 정책에서는 연결된 Provider 외 프로세스의 placeholder 관리가 거부된다.
- Provider 1.2.5는 `CF_PLACEHOLDER_MANAGEMENT_POLICY_CREATE_UNRESTRICTED`만 사용한다. 현재 구조에 필요한 placeholder 생성만 helper에 허용하며 convert/update unrestricted 권한은 계속 열지 않는다. Provider `self-test`가 이 최소 권한 구성을 회귀 검증한다.
- `CfCreatePlaceholders` 성공 뒤 파일/폴더 생성 이벤트와 parent/root update 이벤트를 `SHChangeNotify(..., SHCNF_PATHW | SHCNF_FLUSH, ...)`로 Windows Shell에 전달한다. 실제 디스크에만 생성되고 이미 열린 Explorer가 F5 전까지 갱신되지 않던 두 번째 문제를 함께 해결했다.
- 배포 기준은 Setup/launcher 1.9.17.0, Agent 1.9.17, Provider 1.2.5다. 공개 SHA-256은 Provider `DE73EC50B218DFA33215A6D0E860FB55A4840E493402B4C329C4AF9369E50C2F`, Agent `AB4C37797E25F40DE5D412C7A9F507993A2DE876A7B5A0E0D3F88030519CF4F6`, Setup `B806B0B3F6D1707D8A275E1580D1118CB87B890B44A56EF5CFA31CB3C0F80CD2`다.
- 실제 PC에서 기존 누락 1개가 0개로 회복되고 `아마나`가 Directory+ReparsePoint로 생성됐다. 추가 웹 시험 폴더는 열린 Explorer에 F5 없이 약 4.2초 만에 나타났다. Agent/Provider/launcher 재시작 뒤 health `up-to-date`, manifest 51개 대비 누락 0개, 새 `0x8007018B` 0건을 확인했다.
- backend 테스트 6/6, Agent/Provider/Setup self-test, Provider publish, `git diff --check`, PM2 online/save, 내부·공개 HTTP 200을 확인했다.

절대 회귀 규칙: 현재처럼 namespace reconciliation을 별도 helper가 수행하는 동안 Provider가 sync root에 연결돼 있다면 placeholder 생성 허용 정책을 기본값으로 되돌리지 않는다. 반대로 필요하지 않은 convert/update unrestricted 권한까지 넓히지 않는다. 새 remote placeholder 생성 뒤에는 Shell create/mkdir와 parent/root update 알림을 보내고, 검증은 단순 `Test-Path`뿐 아니라 이미 열린 Explorer에서 F5 없이 항목 수와 이름이 바뀌는 것까지 확인한다.

## 2026-08-29 완료: NAS Drive 1.10.0 안전한 웹 바로가기·CFAPI 상태 기반·재부팅 유지

사용자 요청은 (1) 파일별 동기화 상태 기반, (2) 원하는 항목의 로컬 고정/공간 확보, (3) 동기화 루트 최상단에서 웹 NAS를 더블클릭해 재로그인 없이 진입, (4) 재부팅 뒤 자동 시작과 로그인 유지였다.

- 배포·설치 버전은 Setup/launcher `1.10.0.0`, Agent `1.10.0`, Provider `1.3.0`이다. Provider는 .NET 런타임 사전 설치가 필요 없는 self-contained 단일 EXE다.

- Agent는 업로드 직전에 Provider current-user named pipe로 `dirty`, 성공·충돌 처리 뒤 `commit`을 보내며, Provider는 일반 로컬 파일/폴더를 CFAPI placeholder로 전환하고 in-sync 상태를 설정한다. named pipe 이름은 syncRootId SHA-256으로 분리한다.
- Provider의 `pin`/`free-space` 명령은 CFAPI pin state와 dehydration을 사용한다. 실제 시험 파일에서 일반 `Archive(0x20)`가 업로드 후 `Archive+ReparsePoint(0x420)`, 공간 확보 후 `0x501620`, 다시 고정 후 `0x80420`으로 변하는 것을 확인했다.
- 동기화 루트의 `desktop.ini`는 `[ViewState] FolderType=StorageProviderGeneric`을 사용하고 신규 보기의 기본 열에 `System.StorageProviderUIStatus`를 포함한다. 다만 현재 Windows 11 10.0.26200 실제 Explorer에서는 CFAPI 속성 전환에도 상태 셀 아이콘과 기본 `항상 이 장치에 유지`/`공간 확보` 우클릭 항목이 표시되지 않았다. 내부 기능과 속성만 완료된 상태를 OneDrive 수준의 Explorer UI 완료라고 기록하거나 보고하지 않는다. 다음 단계는 `StorageProviderSyncRootInfo` 기반 정식 Shell 등록 또는 서명된 native shell integration으로 실제 아이콘·메뉴를 노출한 뒤 물리 UI E2E를 통과시키는 것이다.
- 루트에 `NAS Drive 웹 파일관리.url`을 생성하고 로컬 표시 메타데이터로 동기화에서 제외한다. URL에는 비밀번호·세션·장기 토큰을 넣지 않고 `nas-sync://open-web?deviceId=...`만 담는다.
- Agent는 `POST /api/devices/agent/web-session`으로 32-byte 임의 1회 토큰을 요청하고 브라우저를 `GET /api/auth/desktop-handoff`로 연다. 서버는 토큰 원문을 저장하지 않고 SHA-256만 메모리에 45초 보관하며, 1회 사용 후 즉시 소모한다. handoff 순간에도 device owner·revocation을 재검증하고 `/nas` 또는 `/platform` 외 redirect를 거부한 뒤 기존 추적형 30일 웹 세션 쿠키를 발급한다.
- 실제 노트북에서 루트 shortcut/Agent `--open-web`로 Chrome `https://filemanager-nas.com/nas`가 로그인 UI 없이 현재 `cmoeoffice` 계정의 `내 클라우드`를 여는 것을 확인했다.
- 시작 프로그램은 HKCU Run의 정확한 `"%LOCALAPPDATA%\\Programs\\NAS Drive\\NAS-Drive.exe" --background`이며 launcher/Agent/Provider 3개가 실제 실행 중이다. 로그인 토큰은 Windows CurrentUser DPAPI로 보호하고 비밀번호는 저장하지 않는다. UI를 닫아도 백그라운드 동기화는 유지되며 Windows 사용자 로그인 후 자동 복구된다.
- backend `desktopWebSession.js`와 `desktopWebSession.test.js`를 추가했다. 관련 경로는 `backend/index.js`, `backend/nasRoutes.js`, `backend/agents/windows-node/index.js`, `backend/agents/windows-cfapi/Program.cs`, `backend/agents/windows-installer/Program.cs`다.
- 최종 검증은 backend 8/8 tests, Provider self-test, Agent self-test(exit 0), 내부 3030 HTTP 200, 공개 HTTPS 200, PM2 `msp-backend` online이다.

절대 회귀 규칙: 웹 shortcut이나 custom protocol에 인증 비밀을 넣지 않는다. desktop handoff는 짧은 TTL·1회용·hash-only·owner/revocation 재검증을 유지한다. Provider helper 권한은 `CREATE_UNRESTRICTED`만 유지하고 convert/update unrestricted로 넓히지 않는다. 계정 경계는 device token의 owner와 syncRoot owner를 매 요청에서 함께 검증한다. 비밀번호는 로그·릴레이·코드·설정에 저장하지 않는다.

## 2026-08-29 부분 완료: NAS Drive 1.10.1 Windows StorageProvider Shell 통합

- 배포·현재 PC 설치 버전은 Setup/launcher·Agent `1.10.1`, Provider `1.4.0`이다. Provider는 self-contained win-x64 단일 EXE다.
- Provider 등록은 수동 Explorer CLSID/CfRegisterSyncRoot 단독 경로가 아니라 `StorageProviderSyncRootManager.Register(StorageProviderSyncRootInfo)`를 사용한다. sync root ID는 `NASDrive!<현재 Windows SID>!<accountKey>`로 계정·Windows 사용자 경계를 분리한다.
- 등록 정책은 `Full` hydration, `AlwaysFull` population, `AutoDehydrationAllowed`, `AllowPinning=true`다. 실제 Windows 11 탐색기에서 파일 우클릭 메뉴의 네이티브 `항상 이 장치에 유지`와 `공간 확보`, 상태 표시줄의 `이 장치에서 사용 가능`을 확인했다.
- placeholder manifest reconciliation은 별도 helper가 아니라 연결된 Provider 내부에서 수행한다. Agent는 `%LOCALAPPDATA%\NAS-Sync-Agent\manifest-*.json`만 current-user named pipe `sync-manifest`로 전달한다. 외부 helper/CREATE_UNRESTRICTED 방식으로 되돌리지 말고 CONVERT/UPDATE_UNRESTRICTED를 열지 않는다.
- 실제 PC에서 HKCU Run의 `NAS-Drive.exe --background`, launcher/Agent/Provider 3개 프로세스, 버전 파일 `1.10.1`/`1.4.0`, 탐색창 `NAS Drive - cmoeoffice`를 확인했다. 검증용 파일 2개는 완료 후 삭제했다.
- 중요한 미완료: 탐색기 상태 열의 OneDrive형 파일별 아이콘/텍스트는 아직 비어 있다. `StorageProviderItemProperties` best-effort만으로는 현재 PC에서 보이지 않았다. Microsoft CloudMirror 방식의 서명된 MSIX/패키지 `windows.cloudFiles` COM 확장(`IStorageProviderItemPropertySource`, StatusUI)을 추가하고 물리 UI E2E를 통과하기 전에는 이 부분을 완료라고 보고하지 않는다.
- NAS backend `node --test tests/*.test.js` 8/8, Agent/Provider self-test, PM2 online/save, 내부·공개 HTTP 200, ssh/tailscaled/nginx/docker/pm2-root/cloudflared enabled+active를 확인했다.

## 2026-08-29 완료: NAS Drive 1.10.2 Explorer 파일별 상태 열

- 배포 버전은 Setup/launcher·Agent `1.10.2`, Provider `1.4.1`이다.
- 직전 기록의 “상태 열이 비어 있으므로 즉시 MSIX COM 확장이 필요하다”는 진단은 수정한다. 파일의 `System.StorageProviderUIStatus`와 `System.StorageProviderStatus` 데이터는 이미 정상 생성됐지만, 현재 Explorer folder bag에 이름만 같은 `System.Devices.Status*` 열이 캐시되어 잘못 표시된 것이 직접 원인이었다.
- Provider에 `configure-view --root <path>`를 추가했다. 현재 열린 해당 NAS Drive Explorer 창만 찾아 `IColumnManager::SetColumns`로 `System.ItemNameDisplay`, `System.StorageProviderUIStatus`, `System.DateModified`, `System.ItemTypeText`, `System.Size`를 적용한다. Windows 전체 folder bag이나 다른 폴더 보기 설정은 삭제·초기화하지 않는다.
- .NET COM RCW 변환은 이 PC에서 등록되지 않은 TypeLib 오류 `0x80131165`를 냈으므로, Provider는 이미 QI로 확인한 Shell 인터페이스의 vtable을 직접 호출한다. 전역 레지스트리 수정, 관리자 권한, Windows SDK 설치가 필요 없다.
- Agent는 개인 Drive를 열고 700ms 뒤 `configure-view`를 hidden 실행한다. 최초 설치가 Drive를 자동으로 열기 때문에 신규 사용자도 별도 열 설정 없이 상태 열을 받으며, 이후 보기 설정은 Explorer가 해당 폴더에 보존한다.
- 기존 Agent가 만든 일반 remote 폴더는 서버 manifest에 같은 폴더가 확인된 경우에만 `CfConvertToPlaceholder(...MARK_IN_SYNC)`로 승격한다. 일반 파일은 로컬 충돌 가능성 때문에 manifest만 보고 임의 승격하지 않으며, 정상 업로드 commit 뒤에만 전환한다.
- 업로드 중에는 custom item property로 동기화 상태를 표시하고, commit 뒤에는 custom property를 비워 표준 CFAPI 상태(파란 구름/로컬 사용 가능/고정)를 다시 노출한다. 완료 뒤에도 임의의 “동기화 중” 아이콘이 남지 않게 한다.
- 실제 Windows 11 Explorer에서 올바른 `상태` 열이 이름 다음에 나타났고, 온라인 전용 파일과 manifest-confirmed 폴더가 파란 구름, 아직 처리 중인 로컬 항목은 순환 화살표로 표시되는 것을 화면으로 확인했다. 선택 항목 상태 표시줄도 `온라인에서 사용 가능`으로 일치했다.
- 검증: Provider publish/self-contained 성공, Agent self-test 성공, backend tests 8/8, PM2 restart/save 후 `msp-backend` online, 내부 3030과 공개 HTTPS 200.

절대 회귀 규칙: 상태 열 문제를 곧바로 MSIX 부재로 단정하지 말고 먼저 실제 `System.StorageProviderUIStatus` 값과 현재 `IColumnManager` 열 PROPERTYKEY를 각각 확인한다. NAS Drive 창만 수정하며 사용자의 전체 Explorer Bags/BagMRU를 삭제하지 않는다. 서버 manifest로 확인되지 않은 기존 일반 파일을 자동 placeholder 전환하거나 in-sync 처리하지 않는다.

## 2026-08-29 완료: NAS Drive 1.10.3 자동 시작·트레이 재실행 복구

- 사용자 증상은 Windows 재로그인/재부팅 뒤 또는 트레이의 `NAS Drive 종료` 뒤 다시 실행해도 알림 영역 아이콘과 동기화 연결이 복구되지 않는 것이었다.
- 실제 설치 폴더에서 `NAS-Drive.exe`와 `NAS-Sync-Agent.exe`의 SHA-256이 같았다. 네이티브 WinForms 런처가 Node Agent 바이너리로 덮여 있었고, Agent는 파일명만 보고 네이티브 런처가 존재한다고 오인해 legacy tray fallback도 생략했다.
- 기존 Setup의 같은 버전 경로는 Agent 버전/hash만 보고 `이미 설치됨`으로 끝나 손상된 런처를 복구하지 못했다. 또한 launcher `--open`은 Agent만 시작해 사용자가 종료한 native tray를 다시 만들지 않았다.
- Setup/launcher와 Agent를 `1.10.3`으로 올렸다. 같은 버전 실행에서도 런처와 Agent가 동일 hash이거나 런처 버전이 맞지 않으면 런처를 복구 설치하고 다시 검증한다. 정상 설치 후에도 두 실행 파일이 서로 다른지 검증한다.
- launcher `--open`은 유효 프로필이 있을 때 별도 `--background` launcher를 먼저 시작하므로 설정 창을 닫아도 native NotifyIcon과 Agent가 유지된다. HKCU Run은 계속 현재 사용자 경계의 `NAS-Drive.exe --background`를 사용한다.
- Agent는 런처 파일 존재 여부가 아니라 launcher/Agent hash가 다른지를 확인한다. 잘못된 동일 바이너리 설치에서는 Agent 자신을 시작 앱/프로토콜 handler로 사용하고 hidden legacy tray fallback을 켜 최소한 트레이와 연결이 사라지지 않게 한다.
- stale `agent.pid`는 PID 존재만 믿지 않고 실제 실행 파일이 `NAS-Sync-Agent.exe`인지 확인한다. Windows PID 재사용으로 무관한 프로세스를 Agent로 오인하지 않는다.
- 현재 Windows PC에서 런처 `1.10.3.0`과 Agent `1.10.3`을 서로 다른 hash로 복구했고 `NAS Drive 종료` 동작을 재현한 뒤 `--open`으로 native tray launcher·Agent·Provider가 다시 살아나고 health가 `up-to-date`가 되는 것을 확인했다. 설정 창 프로세스를 닫은 뒤에도 세 백그라운드 프로세스가 유지됐다.
- 회귀 금지: 설치/수동 갱신 시 Agent 바이너리를 `NAS-Drive.exe`에 복사하지 않는다. 같은 버전 설치에서도 런처 무결성 검사를 건너뛰지 않는다. `--open`에서 Agent만 시작하고 native tray 복구를 생략하지 않는다.

## 2026-08-29 완료: NAS Drive 1.10.5 완전 초기화 설치·로그아웃·재연결 E2E

- 실제 Windows PC에서 기존 Agent/launcher/Provider를 종료하고 설치 폴더, Agent 상태, HKCU Run, `nas-sync` 프로토콜, 바탕화면 바로가기를 모두 격리 백업한 뒤 최종 Setup `1.10.5.0`을 처음 설치 상태로 실행했다. 개인 동기화 루트 `NAS Drive - <계정>`은 삭제하지 않았고, 설치 전후 사용자 파일 11개·폴더 11개·188,986,092 bytes가 유지됐다.
- 첫 초기화 시험에서 로그아웃했던 동일 `clientDeviceKey`를 재사용하면 서버가 새 Agent token을 발급하면서도 기존 `revokedAt`과 `signed-out` 상태를 남겨 Provider 다운로드가 403이 되는 결함을 실제로 발견했다. `backend/nasRoutes.js`의 정식 `/devices/agent/register` 성공 경로가 새 token hash와 함께 `revokedAt=null`, `syncState=connecting`, `lastError=''`, `status=connected`를 원자적으로 기록하도록 수정했다.
- 계정 경계는 완화하지 않았다. 재활성화 대상은 pairing token의 owner와 같은 ownerKey이면서 같은 current-user machine key를 가진 기존 장치뿐이다. 로그아웃 시 token hash 제거·revoked 상태 전환, 모든 Agent API의 deviceId+token hash 검증은 그대로 유지한다.
- 로그인 전부터 native tray가 실행 중인 첫 설치에서는 로그인 완료 뒤 새 프로필을 즉시 다시 읽지 않아 Provider만 뜨고 Agent가 시작되지 않는 두 번째 결함을 발견했다. Agent `restartBackground()`는 native tray와 별개로 설치된 Agent `--background`도 직접 기동한다. native tray는 2.5초 상태 갱신마다 구성된 계정이 있는데 Agent 프로세스가 없으면 8초 throttle로 Agent를 복구하는 supervisor를 가진다.
- 최종 실제 시험은 완전 초기화→Setup 진행률/완료/설치 후 열기→로그인 연결→로그아웃→서버 token 폐기 확인→같은 계정·같은 폴더 재연결→시작 프로그램 명령을 재부팅처럼 재실행 순서로 통과했다. 각 연결·재연결·부팅 복구 뒤 launcher, Agent, Provider 3개가 실행되고 `agent-health.json`은 `up-to-date`, `needsRelink=false`였다.
- HKCU Run은 정확히 `"%LOCALAPPDATA%\\Programs\\NAS Drive\\NAS-Drive.exe" --background`, custom protocol과 바탕화면 바로가기도 launcher를 가리킨다. 비밀번호는 설정·로그·릴레이·엑셀에 저장하지 않고 Agent token은 Windows CurrentUser DPAPI 파일로만 보관한다.
- 최종 배포 hash: Agent `EF7E400C243364691443170843F88C3D4832AA1D82EABC5BF57DA5DE0D339E84`, Setup `CF20447E56E1E93144C42B464428B4214E3B10B9B60DC96F108932CE811AAA65`.
- 검증: Agent self-test, backend tests 8/8, `node --check`, `git diff --check`, PM2 restart/save 및 `msp-backend online`, 내부 3030·공개 HTTPS 200. `ssh`, `tailscaled`, `nginx`, `docker`, `pm2-root`, `cloudflared`는 모두 enabled+active다.

절대 회귀 규칙: 로그아웃된 장치를 정식 pairing으로 재등록할 때 새 token을 저장하면서 오래된 `revokedAt`을 남기지 않는다. 반대로 pairing/owner/machine 경계 없이 임의 장치를 재활성화하지 않는다. 로그인 완료 뒤 native tray가 이미 존재한다는 이유로 Agent 시작을 생략하지 않으며, 트레이 supervisor의 단일 Agent 복구와 8초 재시도 제한을 유지한다. 초기화·재설치 시험에서 사용자 동기화 루트는 삭제하지 않는다.

## 2026-08-29 완료: NAS Drive 1.10.6 웹 바로가기 오프라인 안내·프로세스 누수 방지

- 사용자가 Drive 루트의 `NAS Drive 웹 파일관리.url`을 눌렀지만 아무 반응이 없었다. 바로가기와 `nas-sync` 등록은 정상이었고 실제 원인은 NAS 전원/Cloudflare tunnel 중단으로 공개 주소가 HTTP 530, Cloudflare error 1033을 반환한 것이었다.
- 숨김 protocol Agent는 오류를 기록한 뒤 `waitIfConsole()`에서 stdin을 기다렸다. `--hidden-bootstrap`을 console 실행으로 잘못 취급해 클릭할 때마다 `NAS-Sync-Agent.exe nas-sync://open-web ...`가 종료되지 않고 누적됐다.
- `waitIfConsole()`은 `--hidden-bootstrap`에서도 즉시 반환한다. `open-web`은 offline, needs-relink, 기타 오류를 분류하고 health를 갱신한 뒤 정상 return한다. 서버 오프라인 메시지는 서버 전원과 Cloudflare 연결을 확인하라고 안내하며, 인증 만료는 NAS Drive에서 다시 로그인하라고 안내한다.
- 오류창은 hidden PowerShell에 의존하지 않는다. Agent가 제목/메시지만 UTF-8 JSON→Base64로 전달하고 설치된 native `NAS-Drive.exe --notify-base64`가 topmost WinForms MessageBox를 표시한다. 인증 token·device secret은 payload에 넣지 않는다.
- 현재 PC를 Setup/Agent/launcher `1.10.6`으로 실제 업데이트했다. 네이티브 오프라인 경고창을 띄우고 닫힌 뒤 launcher 프로세스가 종료되는 것을 확인했다. 서버 복구 상태에서 실제 `.url`을 실행해 Chrome desktop handoff 호출, open-web Agent 잔여 0개, launcher/Agent/Provider 유지, health `up-to-date`를 확인했다.
- 서버에는 1.10.6 Agent/Setup과 update metadata를 배포했다. Agent self-test, backend tests 8/8, `node --check`, `git diff --check`, PM2 restart/save online을 통과했다.

절대 회귀 규칙: custom protocol·웹 shortcut 오류 처리에서 `--hidden-bootstrap` 프로세스를 stdin 대기로 남기지 않는다. 사용자가 여러 번 눌러도 open-web Agent가 누적되어서는 안 된다. 오프라인/재로그인 안내는 native UI로 명확히 표시하되 notification payload에 token, password, handoff URL 같은 인증 비밀을 넣지 않는다. 성공 경로는 1회용 desktop handoff를 계속 사용한다.

## 2026-08-29 완료: NAS Drive 1.10.7 웹 바로가기 간헐 실패 자동 복구·진단

- 실제 Windows Explorer에서 사용자가 `NAS Drive 웹 파일관리.url`을 더블클릭했을 때 native `NAS 웹을 열 수 없음` 창이 재현됐다. 앞선 정상 판정은 이미 열려 있던 Chrome 창을 새 실행 결과로 잘못 연결한 것이므로 정정한다.
- 클릭은 launcher와 Agent까지 전달됐지만 기존 1.10.6은 인식하지 못한 통신 예외를 모두 일반 오류로 축약했고, 해당 실행의 상세 진단도 남기지 않아 사후 원인 구분이 불가능했다. 같은 DPAPI 장치 token으로 `/api/devices/agent/web-session`을 즉시 호출하면 HTTP 200과 신뢰된 handoff URL이 반환되어 계정·장치·바로가기 파일 손상은 아니었다.
- Agent 1.10.7은 web-session 발급을 0/0.8/2/4초 간격으로 최대 4회 재시도한다. 401/403 needs-relink와 신뢰되지 않은 URL은 재시도하지 않는다. `EHOSTUNREACH`, `ENETDOWN`, TLS/인증서 계열, 기존 timeout/reset/5xx를 offline으로 분류한다.
- `%LOCALAPPDATA%\NAS-Sync-Agent\open-web-last.json`에 버전, 시각, stage, attempt, 안전한 code/message를 기록한다. `desktop_*` 1회 token, query token, Agent token header, 전체 URL은 기록 전에 제거한다. 일반 오류창에도 비밀 없는 오류 코드만 표시한다.
- 현재 PC와 NAS 배포 버전은 Agent/Setup/launcher 1.10.7이다. 설치 파일 hash는 Agent `590090D02F7D9752B285E9289264EF533F42B38D7721E199E2E8DEA6B702C75F`, Setup `40358DEA1F228699F73F7E785FD3FC9B57EB9A03E32A785543F0740F83640138`이다.
- 동일 `.url`을 현재 PC에서 연속 3회 실제 실행해 모두 `state=opened`, `stage=launch`, `attempt=1`, notify/open-web 잔여 프로세스 0, Chrome `filemanager-nas.com/nas`를 확인했다. 계정 cmoeoffice, deviceId, DPAPI token, sync root는 보존됐다.
- 검증: Agent/Setup self-test, backend tests 8/8, `node --check`, `git diff --check`, PM2 restart/save online, 내부 3030·공개 HTTPS 200, ssh/tailscaled/nginx/docker/pm2-root/cloudflared enabled+active.

절대 회귀 규칙: open-web 실패를 상세 원인 없이 일반 문구로만 버리지 않는다. 일시 네트워크 오류는 bounded retry 후 판단하고, 인증 실패나 신뢰되지 않은 URL은 반복하지 않는다. 진단 파일과 알림에는 비밀번호, DPAPI 원문, Agent token, desktop handoff token/URL을 절대 기록하지 않는다.

## 2026-08-29 완료: NAS Drive 1.10.8 WEB_PROFILE_MISSING·DPAPI 단발 실행 복구

- 1.10.7 배포 뒤 사용자의 실제 Explorer 더블클릭에서 `WEB_PROFILE_MISSING`이 재현됐다. config에는 cmoeoffice deviceId가 있고 계정별 DPAPI token 파일도 보존돼 있었으므로 실제 profile 삭제가 아니었다.
- 원인은 custom protocol이 만든 단발 hidden Agent에서 PowerShell DPAPI helper가 간헐적으로 빈 결과를 반환할 때 `deviceId 또는 agentToken 없음`을 하나의 `WEB_PROFILE_MISSING`으로 처리한 것이었다. 백그라운드 Agent와 직접 DPAPI/API 검사는 정상이어서 재로그인·token 삭제로 처리하면 안 되는 일시 credential-read 실패였다.
- Agent 1.10.8은 DPAPI 복호화를 0/0.15/0.45/0.9초 간격으로 최대 4회 재시도한다. 성공한 token만 메모리에서 사용하며 원문은 설정·로그·진단에 쓰지 않는다. 최종 실패 시 accountKey, 시도 수, process status와 비밀 없는 error code만 로그에 남긴다.
- deviceId 부재는 `WEB_PROFILE_MISSING`, token 파일이 있으나 복호화가 끝내 실패한 경우는 `WEB_PROFILE_TOKEN_UNAVAILABLE`로 분리한다. 후자는 로그인 정보를 삭제하거나 needs-relink로 바꾸지 않고, 진단 `stage=profile-token`과 tokenFileExists만 기록한다.
- NAS와 현재 PC를 Agent/Setup/launcher 1.10.8로 배포했다. hash는 Agent `1D9141D539478B9722F6B28C69BE7D28B362BED5F7DF5E4A5DD94704B931D1FB`, Setup `9560EBF61C0C7DBB5F8F9406B340CD6FC551E0755E7FD59D1AC6D194374DA092`다.
- Windows Shell `InvokeVerb(open)`으로 동일 `.url`을 5회 연속 실행해 모두 `opened/launch/attempt1/v1.10.8`, native 오류창 0, 8초 뒤 open-web Agent 잔여 0, Chrome `filemanager-nas.com/nas`, health up-to-date/needsRelink=false를 확인했다.

## 2026-08-30 완료: NAS Drive 1.10.9 웹 바로가기와 네이티브 버튼 실행 경로 통합

- 사용자는 트레이/상태 창의 `웹에서 관리` 버튼은 정상인데 동기화 루트의 `NAS Drive 웹 파일관리.url`은 여전히 체감상 열리지 않는다고 확인했다. 해당 클릭의 Agent 진단은 이미 `opened/launch`였으므로 서버 handoff나 계정 profile 문제가 아니라 `.url -> nas-sync:// protocol -> launcher -> Agent` 전달 경로와 실제 버튼의 직접 실행 경로 차이가 남아 있었다.
- 동기화 루트의 관리 바로가기를 인터넷 `.url`에서 Windows 네이티브 `.lnk`로 변경했다. 새 `NAS Drive 웹 파일관리.lnk`는 설치된 `NAS-Drive.exe --open-web`을 직접 호출하며, 이는 정상 동작하는 `웹에서 관리` 버튼과 같은 installed Agent `--open-web --hidden-bootstrap` 경로로 이어진다. 바로가기에는 deviceId나 token을 넣지 않고 현재 로컬 profile을 사용한다.
- Agent는 기존 managed `.url`만 marker를 확인해 제거하고 새 `.lnk`를 생성한다. `desktop.ini`, 새 `.lnk`, legacy `.url` 모두 동기화 대상에서 제외해 서버 파일 목록에 섞이지 않게 유지한다. 로그아웃/비활성화에서는 managed shell shortcut만 정리한다.
- NAS와 현재 Windows PC를 Agent/Setup/launcher 1.10.9로 배포했다. Agent SHA-256은 `DB5647085FDB077E7E8477922C10A1AEA3DD3FA2959D9CAA29198A45566618B2`, Setup/launcher SHA-256은 `B49DF1610FA770B1EBCB5D05E0ACA4BFF315BA4A208FDAA25FC5A37AB12FCFDE`다.
- 현재 PC에서 legacy `.url` 제거, 새 `.lnk`의 Target=`NAS-Drive.exe`, Arguments=`--open-web`, icon/working directory를 확인했다. Windows Explorer Shell의 `InvokeVerb(open)`으로 새 `.lnk`를 실행해 진단이 v1.10.9 `opened/launch/attempt1`로 새로 갱신됐고 native 오류창 0, 종료 대기 뒤 open-web 잔여 0, launcher/Agent/Provider 3개 유지, Chrome 창 제목 `NAS - Chrome`을 확인했다.
- 회귀 금지: 동기화 루트 웹 진입을 다시 `.url` 또는 `nas-sync://` 중간 전달에 의존시키지 않는다. 정상 동작하는 native `웹에서 관리` 버튼과 파일 탐색기 바로가기는 동일한 launcher/Agent 경로를 사용한다. 바로가기 파일에 인증 정보나 장치 식별자를 저장하지 않는다.
- 후속 사용자 확인에서 파일 탐색기 바로가기는 여전히 열리지 않는다고 보고됐다. 따라서 1.10.9 웹 바로가기 항목은 해결 완료가 아니라 **미해결·추가 실제 사용자 클릭 재현 필요** 상태다. 자동 진단의 `opened`와 Chrome 창 제목만으로 사용자 체감 성공을 확정하지 않는다.

## 2026-08-30 완료: NAS Drive 1.10.10 다중 파일 폴더 실시간 업로드 누락 복구

- 사용자가 파일 탐색기에서 `성세실` 폴더를 NAS Drive 루트에 복사했을 때 서버에는 폴더만 생기고 내부 파일은 모두 `동기화 보류 중`으로 남았다. 실제 로컬에는 파일 9개·19,492,519 bytes가 있었으나 Agent state/서버 manifest에는 `성세실` folder 1개만 있었다. Agent health는 잘못 `up-to-date`였다.
- 원인은 root당 하나뿐인 debounce가 `fs.watch({recursive:true})`의 다중 파일 이벤트를 서로 취소한 것이다. 마지막 folder 이벤트만 남으면 `syncFolder`가 빈 폴더만 만들고 내부 파일 이벤트가 사라졌다. 주기 tick은 remote pull만 수행해 누락된 local 파일을 다시 찾지 않았다.
- Agent 1.10.10은 watcher 이벤트 경로를 Set으로 누적하고 0.9초 안정 구간 뒤 root 전체 local/remote 대조를 실행한다. root별 Promise queue로 watcher/startup/periodic 작업을 직렬화하고, 매 15초 local audit를 fallback으로 수행한다. previous state가 비어도 current remote와 비교해 새 local 파일만 올리며 동일 remote 파일은 재업로드하지 않는다.
- 현재 PC를 1.10.10으로 보존 업데이트한 뒤 `성세실`의 내부 파일 9개가 모두 NAS manifest에 올라갔고 총 size 19,492,519 bytes, health up-to-date를 확인했다.
- 별도 `__NAS_Drive_동기화_검증_20260830` 폴더와 동시 생성 파일 A/B/C 3개로 실시간 재현했다. 재시작 없이 약 12초 안에 remote folder 1 + files 3이 모두 등록됐고, 테스트 파일/폴더 삭제도 remote match 0으로 반영됐다. 테스트 자료는 로컬과 NAS에서 모두 정리됐다.
- self-test에 신규 local file/동일 remote/변경 local 판정을 추가했고 source/packaged Agent self-test와 Setup self-test를 통과했다. Agent SHA-256은 `3F3326DD04C872DAD29437341509A82E6FD22C319259FA83FEE098A4D5BA4B08`, Setup/launcher SHA-256은 `C5FF7109F65332DBE8D7B577E0E9AB6343584981C453F4EFC9CF269C259410B7`다.
- Tailscale SSH가 복구된 뒤 branch `cleanup/git-tracking-2026-06-08`와 기존 dirty worktree를 다시 확인하고 1.10.10 source/dist/nasRoutes/relay를 NAS에 배포했다. source Agent self-test, backend node tests 2/2, node check, diff check를 통과했다. PM2 restart/save 후 `msp-backend` online, ssh/tailscaled/nginx/docker/pm2-root/cloudflared 모두 enabled+active, 내부 3030·공개 HTTPS 200을 확인했다. 서버 dist hash도 위 Agent/Setup hash와 일치하며 공개 update version은 1.10.10이다.
- 회귀 금지: 다중 이벤트를 단일 마지막 path로 축약하지 않는다. watcher 작업과 periodic pull을 같은 root에서 병렬 실행하지 않는다. periodic local audit를 제거하지 않으며 서버 manifest 확인 전 `up-to-date`를 표시하지 않는다.
- 검증: Agent/Setup self-test, backend tests 8/8, node/diff check, PM2 restart/save online, 내부·공개 HTTP 200.

절대 회귀 규칙: token 파일이 존재하는 일시 DPAPI read 실패를 profile 삭제나 인증 만료로 취급하지 않는다. 재로그인을 강제하거나 기존 DPAPI 파일을 지우지 말고 bounded credential retry 후 별도 진단한다. token 원문과 복호화된 값은 어떤 로그·오류창·릴레이에도 기록하지 않는다.

## 2026-08-30 완료: NAS Drive 1.10.11 파일별 저장 상태 의미 분리

- 사용자에게 `동기화 완료`가 곧 `이 PC에 다운로드됨`처럼 보이지 않도록 계정 전체 상태와 파일별 로컬 보관 상태를 분리했다. 트레이·상태 창의 정상 문구는 `모든 파일이 최신 상태`가 아니라 `NAS와 동기화됨`이다.
- 파일별 실제 상태는 Windows CFAPI 표준을 계속 사용한다. 파란 구름은 `온라인 전용`으로 NAS에만 원본이 있고 열 때 hydration한다. 초록 체크는 현재 PC에서 사용 가능, 진한 초록 체크는 `이 장치에 항상 유지`다. 우클릭 `공간 확보`는 로컬 내용만 dehydrate하며 서버 원본을 삭제하지 않는다.
- Provider 1.4.2의 Explorer 상태 열 적용 범위를 NAS Drive 루트 하나에서 그 아래 열린 모든 하위 폴더 창으로 확장했다. 문자열 prefix가 비슷한 형제 경로에는 적용하지 않으며 self-test로 경계를 검증한다.
- 연결된 Provider의 current-user named pipe에 `configure-view`를 추가했다. Agent는 15초 간격으로 현재 열린 NAS Drive 보기를 갱신하되 별도 helper 권한이나 전역 Explorer Bags/BagMRU 초기화를 사용하지 않는다.
- 네이티브 상태 창에는 `온라인 전용 / 이 PC에서 사용 가능 / 항상 유지` 설명을 상시 표시한다. 웹이나 다른 장치에서 새로 생긴 파일은 기존대로 allocation 0 placeholder로 시작하고, 사용자가 열거나 고정한 경우에만 로컬 내용을 내려받는다.

절대 회귀 규칙: 계정 전체 `NAS와 동기화됨`과 파일별 로컬 다운로드 여부를 같은 의미로 표시하지 않는다. `온라인 전용`을 오류·보류로 취급하지 않는다. 상태 열 보정은 현재 사용자의 해당 NAS Drive 루트와 하위 Explorer 창에만 적용하며 Windows 전체 보기 설정을 삭제하지 않는다. `공간 확보`나 온라인 전용 전환으로 NAS 서버 원본을 삭제하지 않는다.

## 2026-08-30 요청·진행 릴레이 및 Git 기록 의무화

- 사용자 요청: 진행 중이던 작업을 중단하고 지금까지의 작업을 모두 기록해 GitHub에 업로드한다. 앞으로 모든 GPT 요청 내용과 실제 진행 내용을 릴레이와 Git에 함께 남긴다.
- 보안 처리: 과거 대화에 포함된 계정 비밀번호, DPAPI Agent token, pairing/handoff token, 개인 키와 세션 URL은 릴레이·Excel·Git에 기록하지 않는다. 요청 원문은 의미가 유지되는 비밀 제거 요약으로 남긴다.
- 이번 완료 범위: Agent/Setup/launcher 1.10.11과 Provider 1.4.2를 NAS와 현재 PC에 반영했다. 전역 문구를 `NAS와 동기화됨`으로 분리하고 상태 창에 온라인 전용·이 PC에서 사용 가능·항상 유지 의미를 표시했다. Explorer 상태 열을 정확한 root와 하위 창에 current-user pipe로 갱신한다.
- 실제 검증: 서버에만 임시 파일을 생성해 Windows placeholder 생성, 열기 hydration, pin, 공간 확보 dehydration, 재열기, 서버 삭제의 로컬 반영을 순서대로 확인했다. 테스트 자료는 사용자 루트에서 제거됐고 Agent health는 `up-to-date`로 복귀했다. 현재 PC 계정 설정 해시는 업데이트 전후 동일하며 HKCU 시작 프로그램과 launcher/Agent/Provider가 유지된다.
- NAS 검증: Agent/Setup/Provider self-test, backend tests 8/8, node/diff check, PM2 restart/save, 내부 3030·공개 HTTPS 200, 필수 systemd 6개 enabled+active를 확인했다. Cloudflare/DNS/nginx/OnlyOffice/HWP 설정은 변경하지 않았다.
- 프로젝트 메모리: `Patch_Log`, `Request_Archive`, `Do_Not_Break`, `Feature_Index`, `Relation_Map`, `Code_Map`에 1.10.11 작업과 재발 방지 규칙을 기록했고 수식 오류 0 및 한글 렌더를 재검수했다.
- 앞으로의 규칙: 매 요청마다 이 문서에 날짜, 요청 요지, 진행 내용, 검증, 미완료 항목, 다음 안전 조치를 누적한다. 구현·수정·설정 작업은 Excel 관련 시트도 함께 갱신한다. 매 요청 종료 시 사용자가 명시적으로 금지하지 않는 한 활성 브랜치에 커밋·푸시하며, 코드 변경이 없으면 릴레이 전용 커밋을 만든다. 코드/워크북 변경이 있으면 관련 기록을 같은 커밋에 포함한다. 중단된 작업도 완료로 과장하지 않고 정확한 중단 경계를 기록·푸시한다.

## 2026-08-30 Git 전체 커밋 여부 재확인

- 사용자 요청: 앞서 말한 변경이 일부가 아니라 전체 커밋된 것이 맞는지 확인해 달라.
- 확인 결과: NAS 작업 트리는 변경·미추적 파일이 없는 clean 상태이며 현재 HEAD와 GitHub 원격 `cleanup/git-tracking-2026-06-08`가 `db3c165f39fa292d279057f59b7b597830a6596c`로 일치했다.
- 전체 작업 커밋 `8eb6534`에는 당시 작업 트리의 수정·신규 파일 49개, 10,039 insertions, 727 deletions가 포함됐다. 후속 기록 의무화는 `db3c165`에 포함됐다.
- 남은 항목: 로컬 PC의 빌드용 임시 폴더·렌더 이미지·도구 캐시는 NAS 서비스 저장소 바깥의 작업 산출물이므로 Git 커밋 대상이 아니다. 실제 프로젝트 코드, 배포 바이너리, 테스트, 문서, 릴레이, 프로젝트 Excel은 커밋됐다.

## 2026-08-30 다른 PC ChatGPT/Codex용 Tailscale 인수인계

- 사용자 요청: 다른 컴퓨터의 ChatGPT 앱이 현재 노트북과 NAS의 Tailscale 연결 구조를 즉시 이해하고 프로젝트를 이어갈 수 있도록 릴레이와 별도 문서를 만들고 Git에 올린다.
- 확인된 구조: 현재 Windows 노트북 `limchanyoung`은 Tailscale `100.72.86.10`, Debian NAS `chanyoung`은 `100.80.39.112`다. NAS SSH 사용자는 `limchanyoung`, alias는 `nas`, live 경로는 `/home/limchanyoung/my-service-platform`이다.
- 보안 경계: 문서를 읽는 것만으로 새 PC가 접속 권한을 얻지는 않는다. 새 PC는 같은 Tailnet에 로그인하고 새 PC 전용 SSH 공개키를 NAS에 등록해야 한다. Tailscale auth key, SSH 개인키, 비밀번호, Agent token은 문서·Git·Excel에 기록하지 않는다.
- 새 문서: `docs/AI_MUST_READ_OTHER_PC_TAILSCALE_HANDOFF.md`에 초기 설정, ChatGPT/Codex 시작 프롬프트, 작업 순서, 금지사항, 상태 점검, 장애 분류를 기록했다. 사용자가 직접 받을 수 있도록 Windows 작업 폴더에도 같은 이름의 문서를 유지한다.
- 다음 단계: 이 문서와 릴레이를 먼저 별도 Git 커밋으로 푸시한 뒤, NAS Drive 1.10.11 파일별 상태 표시 작업의 중단 지점을 다시 감사하고 남은 결함을 별도 커밋으로 처리한다.

## 2026-08-30 완료: NAS Drive 1.10.12 오래된 다른 경로 Agent 오인 방지

- 중단 작업 재감사에서 설치 버전 1.10.11, HKCU Run, health 파일은 정상처럼 보였지만 실제 프로세스는 native launcher 하나뿐이고 설치 Agent/Provider가 사라진 상태를 발견했다. 수동으로 정확한 설치 Agent를 시작하면 즉시 Agent/Provider와 동기화가 복구됐다.
- native tray의 `EnsureAgentRunning`은 `Process.GetProcessesByName("NAS-Sync-Agent")` 결과 중 하나라도 살아 있으면 실행 경로를 확인하지 않고 정상으로 간주했다. 과거 다운로드·이전 설치 폴더에 같은 이름의 EXE가 남거나 실행 중이면 정식 `%LOCALAPPDATA%\Programs\NAS Drive\NAS-Sync-Agent.exe`가 없어도 복구를 생략할 수 있었다.
- Setup/launcher/Agent 1.10.12는 Agent 프로세스의 `MainModule.FileName`을 정식 설치 경로와 full-path·대소문자 무시 비교한다. 이름만 같은 다른 경로 프로세스는 건드리거나 종료하지 않고 무시하며, 정식 설치 Agent를 별도로 시작한다. self-test에 동일 경로 허용·다른 경로 거부 회귀 검사를 추가했다.
- 실제 PC 보존 업데이트에서 account config SHA-256을 유지한 채 Agent/launcher를 1.10.12로 교체했다. 다른 임시 폴더의 더미 `NAS-Sync-Agent.exe`를 실행하고 정식 Agent/Provider를 강제 종료한 뒤에도 14초 안에 정식 설치 Agent와 Provider가 자동 복구됐고 health가 `up-to-date`로 돌아왔다. 더미는 시험 후 종료했다.
- 배포 hash: Agent `8FA9593B33A639BE63727CE9721C3E8E730682A60F952441299D4B99F2AB254A`, Setup/launcher `F08FE26B547C92CDE7197D0386F169DA8F82CC191026702E9DACD83168625F0C`, Provider 1.4.2 `417B13A3EDE23BD07CCF76BFA46A58E05A698198AB742442E45E917C966DEAC5`.
- 검증: source/packaged Agent self-test, Setup self-test, backend tests 8/8, node/diff check 통과. NAS PM2 restart/save 후 online, 내부 3030·공개 HTTPS 200. 현재 PC launcher/Agent/Provider 3개, 시작 프로그램, 계정/동기화 루트 보존, health `up-to-date`를 확인했다.

절대 회귀 규칙: Agent supervisor는 프로세스 이름만으로 정상 설치본을 판단하지 않는다. 정식 설치 경로의 실행 파일만 정상 Agent로 인정한다. 다른 경로의 동명 프로세스를 자동 종료하거나 사용자 파일로 오인하지 말고, 정식 Agent를 독립적으로 복구한다. health 파일이 `up-to-date`여도 updatedAt이 오래됐으면 실제 Agent/Provider 프로세스와 heartbeat를 함께 확인한다.

## 2026-08-30 새 PC 자동 구성용 ChatGPT/Codex 시작 프롬프트

- 사용자 요청: 다른 ChatGPT/Codex에 붙여 넣으면 Tailscale 설치부터 SSH와 프로젝트 메모리 확인까지 최대한 스스로 처리하는 프롬프트를 제공한다.
- 문서 갱신: `docs/AI_MUST_READ_OTHER_PC_TAILSCALE_HANDOFF.md` 9절에 winget 설치 확인, Tailscale 공식 설치·로그인, NAS ping, OpenSSH/Git 설치, 장치별 ed25519 키, 안전한 SSH config 병합, host fingerprint, NAS 프로젝트/메모리/서비스 검증, 릴레이·Git 기록 순서를 포함한 복사용 프롬프트를 추가했다.
- 사용자 개입 경계: Windows UAC, Tailscale 웹 로그인, 새 SSH 공개키 최초 등록, host fingerprint 승인은 보안상 사용자가 확인한다. 프롬프트는 이를 우회하거나 비밀값을 요구하지 않고 필요한 순간 한 번만 명확히 요청한 뒤 계속 진행한다.
- 회귀 금지: Tailscale auth key나 SSH 개인키를 프롬프트·Git·릴레이에 넣어 무인 설치를 가장하지 않는다. 공개 사이트 200을 Tailscale/SSH 성공으로 간주하지 않고 각각 실제 명령으로 확인한다.

## 2026-08-30 새 PC GPT의 Git 필독 문서 자동 인식 조건 확인

- 사용자 질문: 새 PC의 GPT가 GitHub에 올라간 내용을 알아서 확인하고 작업하는 구조인지 확인했다.
- 답변/조건: 시작 프롬프트를 새 GPT 대화에 붙여 넣고, 해당 GPT가 터미널·GitHub/SSH 접근 권한을 가진 Codex 작업 환경이면 저장소를 clone 또는 NAS SSH로 연 뒤 AGENTS.md의 필독 순서에 따라 릴레이·Tailscale handoff·Excel을 읽는다.
- 한계: 일반 채팅만 가능한 GPT는 로컬 프로그램 설치, Git clone, SSH 실행을 직접 할 수 없다. 또한 private GitHub 저장소 인증과 Tailscale 로그인/UAC/SSH 공개키 최초 등록은 새 PC 또는 사용자의 승인이 필요하다.
- 안전 원칙: Git 문서는 연결 정보를 설명하지만 Git 접근 권한·Tailnet 가입·SSH 권한을 자동 부여하지 않는다. 권한이 갖춰진 뒤에는 프롬프트가 설치·검증·메모리 확인 순서를 자동으로 이어가게 한다.

## 2026-08-30 새 Windows PC NAS 개발 환경 연결

- 사용자 요청: 새 Windows PC에서 Tailscale 설치, NAS SSH 연결, 프로젝트 메모리 확인과 서비스 검증까지 진행해 이 대화에서 NAS 개발을 이어갈 수 있게 구성한다.
- 로컬 준비: Windows 11에서 Git과 OpenSSH Client를 확인하고 Tailscale 1.102.3을 공식 winget 패키지로 설치했다. 사용자가 Tailscale 계정 로그인을 완료했으며 새 장치 `chan`의 Tailscale IP는 `100.88.246.29`다.
- 네트워크 검증: NAS `chanyoung`(`100.80.39.112`)에 Tailscale ping 2ms와 TCP 22 연결 성공을 확인했다. 공개 `https://filemanager-nas.com`도 HTTP 200이다.
- SSH 구성: 이 PC 전용 ed25519 키와 `%USERPROFILE%/.ssh/config`의 `nas` alias를 구성하고 NAS `authorized_keys`에 공개키만 등록했다. 최초 키 생성 인수 오류로 서명이 거부된 중간 상태는 기존 키 전용 drop-in을 즉시 롤백해 복구했고, 실제 서명이 검증된 키의 로컬 암호를 정상화한 뒤 `limchanyoung`에만 `AuthenticationMethods publickey`를 적용했다. 비밀번호는 Windows 일회 입력창에서 SSH 프로세스에만 전달했으며 파일·로그·Git에 저장하지 않았다.
- NAS 실제 검증: `whoami=limchanyoung`, `hostname=chanyoung`, 브랜치 `cleanup/git-tracking-2026-06-08`, clean worktree를 확인했다. `ssh`, `tailscaled`, `nginx`, `docker`, `pm2-root`, `cloudflared`는 모두 enabled+active, `msp-backend`는 online, 내부 `127.0.0.1:3030`은 HTTP 200이었다.
- 프로젝트 메모리: `AGENTS.md`, 이 릴레이, 다른 PC Tailscale handoff, 메모리 정책과 workbook의 `README`, `Memory_Process`, `Do_Not_Break`, `Feature_Index`, `Relation_Map`, `Network_Config`를 확인했다. Cloudflare/DNS/nginx/OnlyOffice/HWP 설정은 변경하지 않았다.
- 최종 SSH 검증: 새 프로세스에서 `ssh -o BatchMode=yes nas`가 비밀번호 없이 성공했다. 해당 사용자에 대한 유효 정책은 `pubkeyauthentication yes`, `passwordauthentication no`, `kbdinteractiveauthentication no`, `authenticationmethods publickey`다. 실제 코드 변경 요청은 NAS worktree 상태를 다시 확인한 뒤 진행한다.

## 2026-08-30 프로젝트 전체 구성 파악 및 수정 요청 라우팅 준비

- 사용자 요청: 이후 수정 요청의 요점을 즉시 파악할 수 있도록 현재 NAS 프로젝트의 전체 구성을 미리 이해하고 정리한다.
- 확인 범위: 실제 PM2 실행 진입점과 패키지 manifest, backend API·Socket.IO·보안 모듈, React 진입점·Context·핵심 화면, Windows Agent·native installer/launcher·CFAPI Provider, 프로젝트 workbook의 `Feature_Index`, `Relation_Map`, `Code_Map`, `API_Routes`, `Socket_Events`, `Data_Files`, `Network_Config`, `Office_Viewers`를 교차 확인했다.
- 현재 구조: `backend/index.js`가 Express/HTTP/Socket.IO와 서비스 라우터를 결합하고, `backend/nasRoutes.js`가 파일·검색·업로드·버전·휴지통·장치 동기화의 중심이다. frontend는 `App.js`와 Window/Transfer/Chat/Meeting Context를 중심으로 구성되며, Windows 측은 `windows-node/index.js` Agent, `windows-installer/Program.cs` installer/launcher, `windows-cfapi/Program.cs` placeholder·hydration Provider로 분리된다.
- 배포·보안 경계: PM2 live cwd는 `/home/limchanyoung/my-service-platform/backend`다. frontend 변경은 build와 `/var/www/html` 배포 및 bundle hash 검증이 필요하다. 사용자 root 밖 접근과 `.nas_trash`, `.agent_versions`, `.agent_incoming` 노출을 금지하며, token·개인키·비밀번호는 기록하지 않는다.
- 향후 라우팅: 웹 파일 기능은 `nasRoutes.js`와 NAS/FileViewer/Transfer Context부터, 로그인·권한은 `index.js`와 보안 모듈부터, 채팅·회의는 해당 router/Context부터, Windows 동기화는 Agent와 device API부터, Explorer 상태·온라인 전용은 CFAPI Provider부터, 설치·자동복구는 installer/launcher부터 추적한다. 관련 workbook 행과 회귀 규칙을 함께 확인한 뒤 최소 범위로 수정한다.
- 미완료·주의 항목: Explorer 웹 바로가기의 사용자 클릭 의존, Authenticode/SmartScreen, 숨은 PowerShell tray helper의 완전 native 대체, 다중 PC 충돌, 대용량 전송 장애·재개, 규모 진단과 DR E2E는 아직 별도 검증·완료가 필요하다. 과거 patch/fix 스크립트는 현재 진입점으로 오인하지 않는다.
- 로컬 작업 메모리: 새 PC의 Git 저장소 밖 `outputs/NAS_PROJECT_ARCHITECTURE_MEMORY.md`에 구성도, 요청 유형별 최초 확인 파일, 데이터 경계, 회귀 규칙과 기본 작업 절차를 정리했다. 이번 요청은 코드·설정·workbook을 변경하지 않은 구조 감사이므로 이 릴레이만 Git에 기록한다.

## 2026-08-30 진단: Windows NAS Drive 연결 중 고착 및 종료 후 실행 중 오인

- 사용자 보고: 알림 영역의 NAS Drive 창이 간헐적으로 `계정 연결 중`에 고착되고, 웹 PC 연동 또는 설치 파일 실행 시 이미 실행 중이라는 안내가 반복된다. 트레이 메뉴에서 종료해도 같은 안내가 남으며 재부팅 없이 복구되어야 한다. 요청에 따라 이번에는 수정하지 않고 원인만 조사했다.
- 실제 PC 확인: 정식 설치 경로의 native launcher, Node Agent, CFAPI Provider 세 프로세스가 launcher→Agent→Provider 관계로 실행 중이었다. 로컬 health는 `needs-relink`이고 최근 오류는 HTTP 403 `Agent 인증 실패`였다. 로컬 설정에는 두 계정 profile이 남아 있으나 서버의 해당 두 장치 레코드는 모두 revoked이며 token hash가 제거되어 있어 현재 token으로는 재연결될 수 없다.
- 주원인: 폐기된 profile을 로컬 구성에서 격리하거나 유효한 재연동으로 교체하지 않은 채 background Agent가 계속 재시도한다. 시작 시 health를 먼저 `connecting`으로 기록한 뒤 403을 받는 흐름 때문에 사용자에게 연결 시도처럼 보이지만 인증상 성공 가능성이 없는 상태다.
- 종료 결함: native tray의 `NAS Drive 종료`는 `agent.exit` 파일을 쓰고 tray UI만 즉시 종료한다. Agent와 Provider를 직접 종료하거나 종료 완료를 기다리지 않는다. Agent는 최대 약 3초 뒤 exit 파일을 보고 종료하지만 그 경로에는 Provider 정리 보장이 없어, 트레이 아이콘이 사라진 뒤에도 자식 구성요소가 남아 `실행 중` 판정과 충돌할 수 있다.
- 단일 인스턴스 결함: foreground lock은 `foreground.pid`의 PID가 살아 있는지만 확인하고 그 PID가 실제 NAS Agent인지 실행 경로를 검증하지 않는다. 현재도 종료된 PID를 담은 stale lock 파일이 남아 있었다. 다음 실행에서 죽은 PID면 정리되지만 Windows가 같은 PID를 다른 프로세스에 재사용하면 설정창이 없는데도 `이미 열려 있습니다`로 오인할 수 있다. installer mutex, native control-center mutex, Agent PID lock이 서로 다른 방식으로 분리되어 웹 protocol 요청을 기존 인스턴스에 전달하는 통합 IPC도 없다.
- 구분해야 할 메시지: 설치기 mutex의 `NAS Drive 설치 창이 이미 열려 있습니다`, native UI mutex의 `NAS Drive 창이 이미 열려 있습니다`, Agent foreground lock의 `NAS Drive 설정 창이 이미 열려 있습니다`는 서로 다른 잠금이다. 현재 구현은 이 상태들을 사용자에게 하나의 실제 실행 상태처럼 일관되게 설명하거나 자동 복구하지 않는다.
- 다음 안전 조치: 수정 요청이 오면 revoked profile 복구 흐름, 경로 검증된 단일 인스턴스/IPC, tray 종료 시 launcher·Agent·Provider의 bounded graceful shutdown 및 잔존 프로세스 정리, stale lock 회수, 웹 protocol 재연동 E2E를 하나의 수명주기 수정으로 다뤄야 한다. 재부팅을 복구 절차로 요구하지 않으며 계정 설정·DPAPI token 원문·로컬 파일은 보존한다.
- 검증 경계: 이번 요청에서는 프로세스 종료, 재로그인, 재설치, token 삭제, 코드·설정·workbook 변경을 수행하지 않았다. 진단용 읽기와 이 릴레이 기록만 수행했다.

## 2026-08-30 요구사항 확정: 계정 삭제·오류 상황의 무재부팅 안전 복구

- 사용자 요구: 사용자가 계정을 삭제하거나 인증·연결 오류가 발생하더라도 NAS Drive가 고착·오인·무한 연결 상태에 빠지지 않고, 어떠한 일반 장애 상황에서도 일관되게 처리되어야 한다. 오류 복구를 위해 Windows를 재부팅하게 해서는 안 된다.
- 구현 원칙: 계정/장치 revoked·삭제·token 불일치는 정상적인 수명주기 사건으로 분류해 해당 profile만 `needs-relink` 또는 안전한 연결 해제 상태로 전환한다. 다른 정상 profile과 로컬 파일은 보존하며, 성공 가능성이 없는 인증 재시도와 `connecting` 표시를 무한 반복하지 않는다.
- 종료 원칙: 사용자 종료 요청은 launcher·Agent·Provider 전체에 전달하고 bounded graceful shutdown을 기다린 뒤 잔존하는 정식 설치 경로 프로세스만 안전하게 정리한다. stale lock/PID는 실행 경로·프로세스 생성 정보까지 검증해 회수하고, 다른 프로그램이나 다른 경로의 동명 프로세스는 종료하지 않는다.
- 복구 원칙: 웹 protocol, native 로그인, 설치/복구 실행은 하나의 instance coordinator/IPC로 직렬화하고 기존 인스턴스에 요청을 전달한다. 중복 실행이면 막연히 `이미 실행 중`이라고 끝내지 않고 기존 작업 표시, 포커스, 재시도 또는 안전한 stale-state 복구 중 하나로 결정한다.
- 검증 기준: 계정 정상 삭제, 서버측 강제 revoke, token 불일치, 서버/네트워크 중단, tray 종료 직후 재실행, Agent/Provider 강제 종료, stale PID와 PID 재사용, 웹 연동 연속 클릭, installer 동시 실행, 다중 계정 중 한 계정만 폐기된 경우를 E2E 장애 주입으로 검증한다. 모든 경우 재부팅 없이 정상·로그인 필요·오프라인 중 하나의 명확한 상태로 수렴해야 한다.
- 현재 경계: 이번 응답은 이 요구사항과 수용 기준을 확정한 것이며 아직 코드·설정·workbook을 변경하지 않았다. 사용자가 구현 진행을 요청하면 앞선 진단을 기반으로 수명주기 전반을 하나의 수정 단위로 처리한다.

## 2026-08-30 구현: 연결 중 로그아웃·PC 연동 진행·연결 PC 상태 분리

- 사용자 요청: `계정 연결 중` 상태에서도 로그아웃하여 기존 관계를 완전히 끊거나 즉시 다시 연결할 수 있게 한다. 웹 메인 플랫폼의 PC 연동 버튼에는 실제 연동 진행 상태를 확실히 표시하고, 연결된 PC 관리에서는 현재 PC 접속 여부를 명확히 보여준다.
- Agent/launcher 1.10.13: `--open`은 health가 `needs-relink`여도 저장된 profile이 있으면 native control center를 열어 `연결 해제 후 다시 로그인` 버튼에 접근시킨다. 로그아웃은 서버 revoke를 먼저 시도하지만 token이 이미 폐기됐거나 서버가 오프라인이어도 로컬 profile, 계정별 DPAPI credential, personal-drive Provider 등록과 shell metadata를 정리하고 로그인창으로 전환한다. 다른 profile과 사용자 파일은 보존한다.
- pairing 상태: Agent가 유효한 연동 URL을 실제 조회하면 서버 pairing을 `pending`에서 `agent-detected`로 바꾸고 감지 시각을 기록한다. status API는 만료도 `expired`로 명시한다. frontend는 이 상태를 받아 `PC 연동 중`으로 전환한다.
- 웹 UI: PC 연동 dialog를 닫아도 최대 5분 동안 상태 polling을 유지한다. desktop/side 아이콘은 연동 준비, 프로그램 실행 대기, 설치·연동 대기, PC 연동 요청, PC 연동 중을 문구와 pulse dot으로 표시한다. 연결된 PC 관리에서는 heartbeat 기반 `현재 PC 연결됨/현재 연결 끊김/연결 해제됨`과 파일 `연결 중/동기화 중/최신/오류/중지`를 별도 badge로 표시한다.
- 빌드·검증: Agent source self-test, 새 packaged Agent self-test, Setup self-test, Node syntax, C# compile, frontend production build를 통과했다. 로컬 backend 테스트는 desktop handoff 2개와 file trash/version, Office access, password, quota 테스트가 통과했다. `deviceSyncSecurity`의 symlink test는 Windows 개발자 권한 부재로 EPERM이어서 NAS에서 재검증한다. workbook의 `Request_Archive`, `Patch_Log`, `Do_Not_Break`, `Feature_Index`, `Relation_Map`, `Code_Map`을 기존 형식으로 갱신하고 수식 오류 0·관련 시트 렌더를 확인했다.
- 배포 경계: 이 기록 시점에는 source와 Agent/Setup binary 빌드가 완료됐고 실제 NAS pull, backend restart, frontend `/var/www/html` 반영, 현재 Windows PC 보존 업데이트와 재부팅 없는 로그아웃·재연결 E2E가 남아 있다. 완료로 과장하지 않으며 다음 단계에서 NAS clean 확인 후 배포한다.
- 회귀 금지: pairing session, PC heartbeat connection, file sync state를 다시 하나의 모호한 `연결 중`으로 합치지 않는다. 서버 응답 실패를 이유로 로컬 로그아웃을 막지 않으며, 로그아웃 과정에서 다른 계정·사용자 파일·다른 경로의 동명 프로세스를 삭제하거나 종료하지 않는다.

## 2026-08-30 확인: 작업 화면의 대규모 줄 삭제 표시

- 사용자 질문: 작업 화면에 약 20,000줄이 제거된 것처럼 보이는 이유와 프로젝트 손상 여부를 확인해 달라.
- 확인 결과: 기능 커밋 `0d319dd`의 실제 text 변경은 91 insertions, 35 deletions이며 삭제된 프로젝트 파일은 없다. binary 2개와 workbook 1개는 교체된 산출물이라 Git numstat가 줄 수를 표시하지 않는다.
- 표시 원인: 로컬 검증 중 pnpm이 새로 만든 미추적 `pnpm-lock.yaml`/workspace 보조 파일과 artifact-tool이 만든 약 2MB의 미추적 inspect 결과를 저장소에 남기지 않기 위해 제거했다. 기존 Git 추적 파일을 삭제한 것이 아니며 해당 임시 파일은 커밋·push되지 않았다.
- 안전 경계: 사용자 우려를 확인하는 동안 현재 Windows PC의 1.10.13 보존 업데이트는 시작하지 않고 중단했다. NAS source/backend/frontend 배포와 HTTP 200 검증까지 완료된 상태이며, 로컬 PC 설치본 교체·로그아웃 E2E는 사용자 확인 후 이어간다.

## 2026-08-30 구현 계속: 트레이 완전 종료·stale foreground 잠금 복구·현재 PC 1.10.14

- 사용자 요청: 대규모 삭제가 아니라는 확인 후 중단했던 NAS Drive 수명주기 작업을 계속한다. 트레이에서 종료했는데도 Agent/Provider가 남거나 다음 실행이 `이미 실행 중`으로 막히는 경우까지 재부팅 없이 처리한다.
- 종료 보강: native tray의 `NAS Drive 종료`와 새 숨김 `--shutdown-background` 명령이 같은 종료 루틴을 사용한다. `agent.exit`을 보낸 뒤 최대 5초 기다리고, 남은 정식 설치 경로의 launcher·Agent·Provider만 종료한다. `agent.pid`와 exit marker는 정리하지만 account config, 계정별 CurrentUser DPAPI credential, 개인 Drive 및 사용자 파일은 삭제하지 않는다. 다른 경로의 동명 프로세스도 건드리지 않는다.
- 잠금 보강: Agent `foreground.pid`는 PID 생존만 보지 않고 해당 PID의 실행 파일이 현재 Agent 실행 파일과 정확히 같은지도 확인한다. Windows PID가 다른 프로그램에 재사용됐거나 stale 파일만 남은 경우 잠금을 회수해 설정·로그인 흐름을 다시 열 수 있다.
- 버전·현재 PC: Agent/Setup/launcher와 공개 update metadata를 1.10.14로 올렸다. 현재 PC는 설정 SHA-256 `A9EF3F15406401F377D4B1FEF310E067184808B3263F14288E0CA8A0B5B9A4B3`을 전후 동일하게 보존한 채 업데이트했다. Agent hash는 `6243338F3E11D816E247DB02725F9F7B4DCAF32899DCF7D98D36C77141FD1B18`, Setup/launcher hash는 `92BD9326F7B3B99A1C5908DBF8BBB283DDC409CE0DF6249C6DA399618D0BE5D5`다.
- 실제 종료/재시작 검증: 설치 launcher의 `--shutdown-background`가 exit code 0으로 끝난 뒤 정식 설치 launcher·Agent·Provider 잔여가 0이고 `agent.exit`·`agent.pid`가 제거됐으며 설정 hash가 유지됨을 확인했다. 이어 `--background`를 실행해 launcher·Agent·Provider 3개가 다시 시작됐다. 현재 profile은 서버에서 이미 revoked되어 health가 정상적으로 `needs-relink`로 수렴한다.
- 자동 검증: Agent source/packaged self-test, Node syntax, C# compile, Setup self-test를 통과했다. Windows 로컬 backend suite는 symlink 생성 권한이 필요한 `deviceSyncSecurity` 1개만 EPERM이고 나머지 7개가 통과했으며 NAS에서 다시 검증한다. workbook의 관련 6개 시트를 갱신하고 formula error 0, 렌더 확인, 의도된 과거 `??` 사고 기록 외 한글 손상 없음도 확인했다.
- 남은 단계: 이 1.10.14 변경을 GitHub에 push하고 NAS에서 pull한 뒤 backend 테스트, PM2 restart/save, 내부·공개 HTTP, 필수 서비스를 검증한다. 실제 profile 로그아웃은 로컬 연결과 DPAPI credential을 제거하는 사용자 의도 확인이 필요한 동작이므로 별도 확인 전에는 실행하지 않는다.

### 1.10.14 GitHub·NAS 배포 검증

- GitHub commit `1d2b591`로 source, Agent/Setup binary, 공개 update version, workbook, relay를 push했다. NAS live worktree가 이 commit으로 fast-forward했고 clean 상태다.
- NAS에서 Agent source self-test와 backend tests 8/8을 통과했다. Windows에서 권한 때문에 EPERM이었던 symlink 경계 보안 테스트도 NAS에서는 정상 통과했다.
- `msp-backend`를 restart/save한 뒤 online을 확인했다. `ssh`, `tailscaled`, `nginx`, `docker`, `pm2-root`, `cloudflared`는 모두 active이고 내부 `http://127.0.0.1:3030`과 공개 `https://filemanager-nas.com`은 HTTP 200이다.
- NAS 배포 binary hash는 현재 PC 설치본과 일치한다: Agent `6243338F3E11D816E247DB02725F9F7B4DCAF32899DCF7D98D36C77141FD1B18`, Setup/launcher `92BD9326F7B3B99A1C5908DBF8BBB283DDC409CE0DF6249C6DA399618D0BE5D5`.
- 완료 경계: 종료·재시작·stale lock 복구와 서버 배포는 검증됐다. 현재 활성 로컬 profile은 이미 서버에서 revoked되어 `needs-relink`가 정상이다. 실제 `연결 해제 후 다시 로그인` 실행은 해당 profile과 DPAPI credential을 제거하므로 사용자에게 대상 동작을 다시 알리고 확인을 받은 뒤 진행한다.

## 2026-08-30 상태 일관성 교정: PC 앱과 NAS 웹 PC 연동 상태

- 사용자 질문/교정: PC에 설치된 NAS Drive가 표시하는 상태와 NAS 서버의 PC 연동 상태는 항상 같아야 하는 것 아닌지 확인했다.
- 확인 결과: 같은 실제 관계를 가리켜야 한다는 요구는 맞지만 현재 1.10.14가 매 순간 동일 상태를 보장한다고 말할 수는 없다. 로컬 앱은 `agent-health.json`을 즉시 읽고 인증 403을 `needs-relink`로 바꾸며, 서버는 Agent heartbeat의 `lastSeenAt`과 `syncState`를 저장한다. 웹은 9초 heartbeat timeout과 15초 API polling을 사용하므로 정상 전이에도 짧은 시간차가 있다.
- 네트워크 경계: NAS/네트워크가 끊긴 상태에서 사용자가 로컬 관계를 해제하면 서버는 그 사건을 즉시 받을 수 없다. 따라서 물리적으로 항상 동시 갱신은 불가능하지만, 웹이 오래된 상태를 `연결됨`으로 단정하지 않고 마지막 확인 시각·오프라인·로컬 해제 미반영을 명확히 구분하고 재연결 시 수렴시켜야 한다.
- 상태 축: 계정 관계(`linked/revoked/needs-relink`), PC 접속(`online/offline`), 파일 동기화(`connecting/syncing/up-to-date/error/paused`), 신규 pairing(`pending/agent-detected/connected/expired`)은 서로 다른 축이다. 양쪽에서 같은 축의 의미는 일치해야 하지만 이 네 축을 한 문구로 합치면 안 된다.
- 미완료: 서버 권위의 관계 상태와 로컬 상태를 공통 revision/event로 조정하고, 웹의 polling 지연과 오프라인 로컬 로그아웃 pending reconciliation을 표시·수렴시키는 E2E는 아직 구현되지 않았다. 이 보강 전에는 “양쪽 상태가 항상 같다”고 완료 보고하지 않는다.

## 2026-08-30 검토: Explorer 왼쪽 NAS Drive 온라인·오프라인 표시

- 사용자 질문: Windows 파일 탐색기 왼쪽 탐색창의 NAS 저장소 항목에서도 현재 사용 가능한 온라인 상태인지, NAS/연결 경로 오프라인이나 계정 연결 불일치인지 아이콘과 마우스 hover 이유로 표현할 수 있는지 물었다. 이번 요청은 가능성 검토이며 코드는 변경하지 않는다.
- 확인 결과: Cloud Files sync root 등록은 Explorer 탐색창에 custom name/icon을 제공하고 현재 Provider도 `StorageProviderSyncRootInfo.IconResource`, root `desktop.ini` icon/InfoTip, `SHChangeNotify`를 사용한다. 따라서 온라인·연결 중·오프라인·인증 필요에 따라 별도 branded icon/badge를 선택하고 shell refresh를 요청하는 방식은 구현 가능하다.
- 정식 상세 UI: 최신 Windows 11의 `StorageProviderStatusUI`/`IStorageProviderStatusUISource`는 `InSync`, `Offline`, `Error`, `Warning`, `Syncing`, `Paused` 상태와 ProviderStateIcon/Label, MoreInfo UI·복구 command를 Explorer command bar/flyout에 제공한다. 상세 이유와 로그인/재시도 동작은 이 표면이 탐색창 hover보다 안정적이다. 현재 unpackaged Provider 구조에서 COM/manifest/MSIX 요구와 실제 Windows build 동작은 별도 prototype E2E가 필요하다.
- 한계: 탐색창 항목의 동적 hover 문구는 Microsoft가 보장하는 전용 provider status surface가 아니고 Explorer icon/InfoTip cache로 갱신이 늦거나 표시되지 않을 수 있다. 따라서 hover만 유일한 안내로 사용하지 않고 상태별 아이콘, 선택 시 공식 status flyout, tray/control center를 함께 제공해야 한다.
- 원인 정확도: HTTP timeout/530/1033만으로 NAS 전원 꺼짐과 Cloudflare tunnel/인터넷 장애를 항상 구별할 수 없다. 확정 가능한 `계정 인증 만료/연결 해제`, `동기화 일시 중지`는 구체적으로 표시하고, 구분 불가능한 경우는 `NAS 또는 연결 경로 오프라인`처럼 과장 없는 범주와 마지막 정상 확인 시각을 표시한다.
- 권장 상태: 파란/초록 정상, 노랑 연결 중·재시도, 회색 NAS 또는 연결 경로 오프라인, 빨강 계정 다시 연결 필요를 사용하고 색만 의존하지 않도록 작은 badge 형태·텍스트 상태도 병행한다. 앞선 공통 state revision 작업과 같은 원천을 사용해야 PC 앱·웹·Explorer가 서로 모순되지 않는다.

## 2026-08-30 구현·배포: 공통 장치 상태 revision과 Explorer 상태 아이콘

- 사용자 요청: PC 앱과 NAS 웹의 PC 연동 상태가 같은 기준으로 수렴하게 하고, Windows 파일 탐색기 왼쪽 NAS Drive에서도 온라인·동기화·오프라인·계정 불일치와 가능한 원인을 확인할 수 있도록 가능한 범위를 모두 구현·설치·배포·검증한다. 별도 권한 질문 없이 진행하되 사용자 파일과 계정 데이터는 보존한다.
- 서버 공통 상태 계약: `backend/nasRoutes.js`가 `relationshipState`, `connectionState`, `syncState`, `reasonCode`, `reasonLabel`, `stateRevision`, `stateChangedAt`, `lastConfirmedAt`, `offlineAfterMs`를 장치 응답에 제공한다. register, heartbeat, pause/resume, revoke, desktop logout, 대량 변경 보호 상태가 바뀔 때 revision을 단조 증가시킨다. 인증을 약화하는 무인증 상태 보고는 추가하지 않았다.
- 웹 최신성 보장: `ServicePlatform`은 Socket.IO와 15초 polling 결과를 device별 revision으로 병합하고 낮은 revision을 버린다. 서버가 마지막으로 online이라고 보낸 뒤 heartbeat가 끊겨도 1초 local clock과 서버의 9초 경계로 즉시 offline을 계산한다. 관계/접속/파일 동기화/pairing 축은 합치지 않고 연결 PC 관리에 사유·마지막 수신·revision을 함께 표시한다.
- Explorer 표시: Agent 1.10.15는 `up-to-date`, `connecting`, `syncing`, `offline`, `paused`, `needs-relink`, `updating`, `error`용 32px 상태 ICO를 설치 폴더에 생성한다. personal Drive의 `desktop.ini` IconResource와 InfoTip을 같은 상태·친화적 사유로 갱신한다. Provider 1.4.3은 HKLM SyncRoot 등록에서 NamespaceCLSID를 읽기만 하고 HKCU의 해당 DefaultIcon만 상태 아이콘으로 바꾼 뒤 Shell 갱신을 알린다. Explorer 강제 재시작·전역 Bags 삭제·사용자 pin 초기화는 하지 않았다.
- 현재 PC 실제 검증: 1.10.15/Provider 1.4.3/새 launcher를 보존 업데이트했다. 서버에서 이미 폐기된 현재 profile은 `needs-relink`로 수렴했고 health와 InfoTip은 `이 계정 연결이 더 이상 유효하지 않습니다. 로그아웃하거나 다시 연결하세요.`로 표시됐다. registry NamespaceCLSID DefaultIcon과 root desktop.ini가 `nas-drive-status-needs-relink.ico`를 가리키며 실제 Explorer 탐색창에 NAS Drive 상태 아이콘이 렌더링되는 화면을 확인했다. 로컬 파일·두 profile config·DPAPI credential은 삭제하지 않았다.
- 자동 검증: Agent source/packaged self-test, Provider publish/self-test, Setup self-test, Node syntax, `git diff --check`, frontend production build를 통과했다. Windows backend 테스트 7개가 통과했고 `deviceSyncSecurity` 전체 파일은 비관리자 symlink 생성 EPERM으로만 중단됐지만, NAS Linux에서 해당 경계 테스트를 포함한 backend 8/8과 Agent source self-test가 모두 통과했다. workbook 관련 5개 시트를 기존 스타일로 렌더하고 formula error 0을 확인했다.
- Git/NAS 배포: 기능 commit `ab4a371`을 GitHub branch `cleanup/git-tracking-2026-06-08`에 push하고 NAS live worktree를 fast-forward했다. NAS에서 frontend를 build하고 `msp-backend`를 restart/save했다. `ssh`, `tailscaled`, `nginx`, `docker`, `cloudflared`가 active, PM2 `msp-backend`가 online이며 내부 3030과 공개 HTTPS는 HTTP 200이다. 배포 SHA-256은 Agent `5629365D2771578C8B8A86726ABDBB3199F960AE694DDB92DD9523F0DA1F20BA`, Setup `D75A31C4A5A349087CDFE71C13589CD9F0E2EAF5CE853E5F6E19D1462EE3FCDA`, Provider `6AEE41722F70EE66CA071BC06A1A4AA21A453EFCE6FD744C3EC77903A9A185F4`다.
- 정확한 한계: 네트워크가 끊긴 순간 로컬 해제 사건을 서버가 즉시 알 수는 없으므로 모든 화면의 같은 millisecond 갱신을 약속하지 않는다. 대신 서버 revision, 9초 timeout, reconnect 수렴으로 오래된 online이 최신 상태를 덮지 않게 했다. Explorer 왼쪽 hover는 Windows가 보장하는 전용 상태 UI가 아니므로 InfoTip은 best-effort이고, 상태 아이콘·상태 열·tray/control center·웹 관리 화면을 함께 유지한다. timeout만으로 NAS 전원과 인터넷·터널 장애를 구분하지 않고 `NAS 또는 연결 경로 오프라인`으로 표시한다.

## 2026-08-30 수정·검증: PC 연동 클릭 오프라인 전환과 Explorer 표시 실효성

- 사용자 재현: 정상 연결 직후 NAS 웹의 `PC 연동중` 아이콘을 클릭했을 뿐인데 웹은 서버 오프라인, 트레이는 주황색 `연결 중`으로 바뀌었다. Explorer 왼쪽 NAS 항목의 상태 표시도 노트북에서 사실상 보이지 않는다고 확인했다.
- 연결 오판 원인: 서버는 Agent register만 끝나도 pairing을 connected로 바꾸고 `lastSeenAt=now`를 기록해 새 token의 heartbeat가 오기 전 약 9초를 실제 online으로 오인했다. 웹도 pairing snapshot을 live 장치 상태처럼 사용했고 active pairing 아이콘 클릭이 완료 전 드라이브 열기 흐름으로 재진입했다. Agent는 시작 시 긴 reconcile 전에 정규 heartbeat timer가 없어 서버 timeout을 넘길 수 있었다.
- 오류 루프 원인: 과거 state가 `remotePaths`만 가진 profile에서 서버가 이미 삭제한 온라인 전용 placeholder를 로컬 신규 파일로 오판했다. 원본이 없는 미수화 CFAPI 파일의 read/rename은 `UNKNOWN`으로 실패해 upload 오류와 `connecting/error` 반복을 만들었다.
- 1.10.16 수정: register는 `lastSeenAt=null`로 시작하고 새 credential heartbeat만 online을 확정한다. pairing status는 오래된 pairing snapshot 대신 현재 장치 record를 반환한다. 웹은 활성 pairing 클릭 시 진행창만 다시 열며 canonical live 장치가 확인되기 전 완료 처리하지 않는다. Agent는 시작 heartbeat watchdog, 단계별 오류 기록, legacy remotePaths 안전 이관을 적용한다. 서버 manifest가 삭제를 확정한 파일이면서 미수화 placeholder의 trash rename만 실패한 경우에만 해당 placeholder를 제거한다. hydrated/local 파일과 서버가 삭제를 확정하지 않은 경로에는 이 fallback을 적용하지 않는다.
- Explorer 표시 보강: 16px에서 거의 보이지 않던 작은 점과 브랜드와 같은 정상 파랑을 폐기했다. 전체 구름을 상태색으로 바꾸고 정상은 초록 체크, 오프라인은 주황 느낌표, 오류·재연결 필요는 빨간 X, 일시 중지는 정지 기호로 표시한다. 열린 Explorer의 고정 항목은 shell 캐시로 갱신이 지연될 수 있어 desktop.ini·InfoTip을 유지하고 탐색기 재오픈 뒤 검증한다.
- 현재 PC E2E: 설치 설정 SHA-256을 보존한 채 최종 Agent/launcher를 교체했고 health가 `up-to-date`로 유지됐다. 서버 manifest에서 이미 사라진 미수화 placeholder 14개만 정리됐으며 NAS 실제 사용자 루트의 원본을 삭제하지 않았다. Chrome의 실제 `NAS Drive 열기` 버튼을 클릭한 뒤에도 웹 `최신 상태`, Agent `up-to-date`, launcher·Agent·Provider 프로세스가 유지됐다. Explorer를 닫고 다시 열어 `NAS Drive - cmoeoffice` 제목 아이콘에 초록 구름+체크가 보이는 화면을 확인했다. 왼쪽 고정 목록의 같은 창 즉시 갱신은 Windows cache 특성상 보장하지 않는다.
- 검증: Agent source/packaged self-test, Setup self-test, backend password/Office/quota/trash/version/desktop handoff 테스트, frontend production build와 `git diff --check`를 통과했다. `deviceSyncSecurity` 전체 실행은 Windows 비관리자 symlink 생성 EPERM에서만 중단됐다. NAS는 기능 commit `1c1c5d7`을 받아 필수 서비스 active, PM2 online, 내부 3030·공개 HTTPS 200을 확인했다.
- 회귀 금지: 장치 등록을 연결 완료로 취급하지 않고 반드시 새 token heartbeat로 online을 확정한다. active pairing 아이콘 클릭으로 새 pairing을 만들거나 완료 전 open-drive를 호출하지 않는다. 서버 삭제가 확인되지 않은 사용자 파일이나 hydrated/local content를 placeholder fallback으로 제거하지 않는다. Explorer의 best-effort 아이콘만 유일한 상태 근거로 사용하지 않고 tray/control center·웹 canonical 상태를 함께 제공한다.

## 2026-08-30 NAS Drive 1.10.17 전면 장애 주입·실화면 검증

- 사용자 요청: 연결 중 고착, 웹 PC 연동 재클릭, 종료 뒤 `이미 실행 중` 오판, 계정 삭제·인증 불일치, Explorer 왼쪽 상태 표시와 가능한 일반 장애를 모두 고려해 재부팅 없이 수렴시키고, 코드만 보고 끝내지 말고 실제 화면으로 확인한다.
- 고DPI/제어창: 이 PC의 300% DPI에서 installer/control center가 자동 배율과 명시 좌표를 이중 적용해 하단 동작과 일부 버튼 문구가 잘렸다. manifest를 PerMonitorV2로 명시하고 폼을 `AutoScaleMode.None`, 모든 label/button을 픽셀 환산 `Program.UiFont`로 통일했다. 최종 PrintWindow에서 계정·동기화 상태·저장 위치·파일 상태 안내와 `NAS Drive 열기/웹에서 관리/로그아웃/창 닫기`가 모두 보이는 것을 확인했다.
- 경로/중복 창: Windows 인자 quoting이 모든 역슬래시를 이중화해 `NAS Drive 열기`가 문서 폴더로 갈 수 있었다. 정식 Windows argv quoting으로 교정하고 실제 버튼 클릭 뒤 Explorer COM 경로가 `C:\Users\peter\NAS Drive - cmoeoffice`인지 확인했다. desktop shortcut을 연속 실행해도 더 이상 `이미 열려 있습니다` 모달을 띄우지 않고 기존 제어창 하나를 복원한다.
- 종료-재실행 경쟁: `--shutdown-background` 실행 250ms 뒤 바로 desktop shortcut을 열면 종료 cleanup이 새 launcher/Agent까지 죽여 연결 중에 고착되는 사용자 증상을 실제 재현했다. `Local\NAS-Drive-Background-Shutdown` mutex와 종료 시작 시점 exact-path PID snapshot을 도입해 이후 시작된 PID를 보호한다. 재시험에서 background launcher+제어창, Agent 1개, Provider 2개, visible window 1개와 health `up-to-date`가 유지됐다. `창 닫기`는 제어창만 닫고 background 구성요소를 유지한다.
- Agent/Provider 장애: 정식 Agent를 강제 종료하자 native supervisor가 새 exact-path Agent를 복구했고 약 13초 안에 `up-to-date`로 수렴했다. 활성 Provider를 강제 종료한 경우에는 이전 구현이 복구하지 못해 Provider 생존 감시, syncRootId 기반 orphan PID 재발견, sync root `register` 재확인 후 `serve` 재시작을 추가했다. 재시험에서 새 Provider PID와 pidfile이 일치하고 health가 복구됐다.
- 서버/인증 장애: PM2의 `msp-backend`만 중단해 로컬 health와 실제 control center가 `NAS 서버가 꺼져 있거나 인터넷에 연결할 수 없습니다`로 바뀌는 것을 확인했고 즉시 restart/save 후 내부·공개 HTTP 200과 `up-to-date` 복구를 확인했다. 폐기된 DPAPI token 복사본으로 인증 불일치를 주입해 16초 뒤에도 `계정 다시 연결 필요`와 `연결 해제` 동작이 유지되는 화면을 확인했다. stale health 판정은 이제 `needs-relink/error/paused`를 임의로 offline으로 덮지 않는다. 원래 활성 credential은 SHA-256 동일성을 확인해 복구했고 임시 token backup은 제거했다.
- 웹 PC 연동 실제 클릭: Chrome의 `NAS Drive 열기 · 우클릭: 연결 관리`를 실제 클릭해 외부 앱 확인창의 `NAS Drive Setup 열기`를 승인했다. local control center가 열리고 health `up-to-date`, launcher·Agent·Provider가 유지됐다. 클릭 자체가 새 pairing이나 offline 전환을 만들지 않았다.
- Explorer 실제 화면: 정상 재개방 화면에서 제목과 왼쪽 고정 NAS 항목이 초록 구름+체크, PM2 중단 뒤 재개방 화면에서 주황 구름+느낌표로 보이는 것을 확인했다. `desktop.ini` InfoTip과 SyncRoot namespace registry는 상태에 맞게 즉시 바뀐다. 다만 이미 열린 Explorer 탭·빠른 액세스 항목은 Windows Shell이 icon/InfoTip을 캐시해 알림과 refresh 후에도 이전 색을 유지하거나 한 전이 늦을 수 있다. Explorer 프로세스 강제 종료나 재부팅을 복구 방법으로 사용하지 않고 2단계 Shell refresh를 best effort로 수행한다. 실시간 권위 UI는 tray/control center/web이며 Explorer 표시는 재개방 시 정확함을 수용 경계로 기록한다.
- 검증: Agent source/package self-test와 Setup self-test, backend password/Office/quota/version/trash/desktop handoff 7개가 통과했다. `deviceSyncSecurity`는 Windows 비관리자 symlink 생성 EPERM에서만 중단돼 NAS Linux에서 재실행한다. frontend 개별 10 tests는 통과했지만 로컬 전체 App suite와 production build는 현재 설치된 pnpm 의존성의 `react-router/dom` 및 eslint `react-app` 해석 오류로 중단돼 NAS의 clean 의존성 환경에서 재검증한다. `git diff --check`는 통과했다.
- 데이터 보존/미실행 경계: 활성 profile 실제 `로그아웃` 클릭은 서버 relation과 로컬 DPAPI credential 제거 후 재로그인 자격 증명이 필요하므로 실행하지 않았다. 대신 폐기 token 격리 주입으로 needs-relink 화면과 연결 해제 버튼 활성 상태를 실제 확인했다. 사용자 파일, active config/token, Cloudflare/DNS/nginx/OnlyOffice/HWP 설정은 변경하지 않았다. 이전 폐기 profile `chanchanchan`은 현재 config와 Explorer에 남아 있으나 사용자 확인 없이 삭제하지 않았다.
- 기록: workbook `Request_Archive`, `Patch_Log`, `Feature_Index`, `Do_Not_Break`를 기존 형식으로 갱신하고 관련 범위를 렌더했으며 formula error 0을 확인했다. 다음 단계는 GitHub push, NAS fast-forward, Linux 전체 보안 테스트, PM2 restart/save, 필수 서비스와 내부·공개 HTTP, 배포 binary hash를 검증하는 것이다.

### 1.10.17 GitHub·NAS 최종 배포 검증

- 기능·binary·workbook·relay commit `b793a21`을 GitHub branch `cleanup/git-tracking-2026-06-08`에 push했고 NAS live worktree가 clean fast-forward로 받았다.
- NAS에서 Agent source self-test와 backend tests 8/8을 통과했다. Windows에서 symlink 권한 EPERM이었던 `deviceSyncSecurity` 경계도 Linux에서 정상 통과했다. frontend clean build는 기존 eslint warning만 남기고 성공했으며 `main.18c5b581.js`를 생성했다.
- `msp-backend`를 restart/save한 뒤 online을 확인했다. `ssh`, `tailscaled`, `nginx`, `docker`, `pm2-root`, `cloudflared`는 모두 active이고 내부 `http://127.0.0.1:3030`과 공개 `https://filemanager-nas.com`은 HTTP 200이다.
- NAS 배포 binary와 현재 PC 설치본 hash가 일치한다. Agent SHA-256은 `7D6821CBBC376A448A43B1070F0865140EF1FD22759E77421521EF21AA2C1717`, Setup/launcher SHA-256은 `C0D2DBC9BA45706AE65016C924F5760E138243491C82863C75C3383E485740F2`다.
- 최종 정상 상태: 현재 PC health는 `up-to-date`, 제어창은 닫혀 있고 background launcher·Agent·계정별 Provider가 실행 중이다. PM2 backend와 공개 사이트가 정상이다. 사용자 파일·활성 계정 credential은 보존됐다. 실제 활성 로그아웃과 폐기 legacy profile 삭제는 자격 증명/관계 제거 동작이므로 자동 실행하지 않았다.
## 2026-08-30 NAS Drive 1.10.18 웹 브라우저·Chrome 프로필 선택 및 자동 로그인

- 사용자 요청: NAS Drive의 웹 바로가기/웹에서 관리 버튼이 기본 브라우저를 즉시 열지 않고 브라우저와 Chrome/Edge 사용자 프로필을 선택하게 하며, 선택한 프로필에서 현재 NAS Drive 계정으로 웹 NAS에 자동 로그인하고, 새 PC의 개인 Drive 루트에 관리 바로가기를 자동 생성·삭제 후 복구하게 한다.
- 확인: 기존 `/api/devices/agent/web-session`과 `/api/auth/desktop-handoff`는 장치 소유자에 결합된 45초·1회용 token을 발급·소비한 뒤 선택된 브라우저에 30일 세션 쿠키를 설정한다. NAS 로그인은 Google OAuth가 아니므로 Google 쿠키/비밀번호를 읽거나 별도 OAuth 앱을 추가하지 않는다.
- 구현: `backend/agents/windows-node/web-browser.js`에 표준 설치 경로 Chrome/Edge 탐지, 8MB 제한 `Local State`의 `profile.info_cache` 읽기, 숨김·비표준 프로필 제외, HMAC 임시 프로필 token과 `shell:false` 실행을 추가했다. 설치 launcher는 Chrome/Edge와 대표 Google 계정을 보여 주는 native picker를 소유한다. Explorer 바로가기, control center, tray가 같은 `--open-web` 경로를 사용하고 Agent가 브라우저 executable realpath와 `Default`/`Profile N` 실제 디렉터리를 재검증한다. 선택을 취소하면 handoff를 만들지 않고 선택을 완료한 뒤에만 45초·1회용 NAS handoff를 요청한다.
- 바로가기 수명주기: 개인 Drive 루트의 `NAS Drive 웹 파일관리.lnk`는 설치 launcher와 `--open-web`를 가리킨다. background tick에서 누락을 다시 만들며 `WindowStyle=1`로 변경해 선택창이 최소화되지 않고 일반 창으로 표시된다.
- 현재 PC 실검증: 1.10.18 Agent/Setup을 빌드·설치하고 실제 Explorer 바로가기를 열어 `NAS 웹에서 열기` native 창이 앞에 표시되는 화면, Chrome 6개 프로필과 대표 계정, 최근 프로필 선택을 확인했다. `선택한 브라우저로 열기` 뒤 로컬 진단은 `state=opened`, `browser=chrome`이고 서버의 persistent device-bound handoff가 즉시 소비됐다. 선택된 Chrome은 로그인 화면 없이 `filemanager-nas.com/nas`의 `내 클라우드` 파일 목록을 표시했다. 바로가기를 복구 가능한 위치로 옮기자 약 3초 안에 같은 target/argument와 `WindowStyle=1`로 재생성됐다.
- 검증: desktop handoff/browser 단위 테스트 4/4, source/packaged Agent self-test, Setup self-test, C# compile, `git diff --check`를 통과했다. workbook의 `Request_Archive`, `Patch_Log`, `Feature_Index`, `Relation_Map`, `Do_Not_Break`, `Code_Map`을 갱신하고 각 범위를 렌더했으며 새 formula error와 한글 깨짐이 없음을 확인했다. 배포 version은 1.10.18이다.
- 안전 경계: Chrome 쿠키·비밀번호·로그인 token을 읽지 않는다. 표시 이메일은 `Local State`의 대표 프로필 계정일 뿐이며 NAS 인증은 기존 장치 소유자에 결합된 handoff만 사용한다. Portable/회사 정책형 별도 User Data는 자동 감지하지 않고 시스템 기본 브라우저 fallback을 유지한다. 사용자 파일과 활성 DPAPI credential은 보존했다.

### 1.10.18 GitHub·NAS 최종 배포 검증

- 기능·binary·workbook·relay commit `22228ef`을 GitHub branch `cleanup/git-tracking-2026-06-08`에 push했고 NAS live worktree가 clean fast-forward로 받았다.
- NAS에서 Agent source self-test와 backend tests 10/10을 통과했다. Windows 비관리자 환경에서 symlink 생성 EPERM이었던 `deviceSyncSecurity` 경계도 Linux에서 정상 통과했다.
- `msp-backend`를 restart/save한 뒤 online을 확인했다. `ssh`, `tailscaled`, `nginx`, `docker`, `pm2-root`, `cloudflared`는 모두 active이고 내부 `http://127.0.0.1:3030`과 공개 `https://filemanager-nas.com`은 HTTP 200이다.
- NAS 배포 binary와 현재 PC 설치본 hash가 일치한다. Agent SHA-256은 `900209166764DCC4421525C391BB4F3CF6FD99FB54D62B87D564E9D69731A8EB`, Setup/launcher SHA-256은 `D586E4099A31593B5C16FCA36CC6A70E67809FF94EECE0AAA8886B710C419931`이다.
- 최종 현재 PC 상태는 health `up-to-date`, `needsRelink=false`이고 설치 launcher·Agent·계정별 Provider가 실행 중이다. 웹 바로가기는 target `NAS-Drive.exe`, argument `--open-web`, `WindowStyle=1`이다. 사용자 파일·활성 계정 credential·Cloudflare/DNS/nginx/OnlyOffice/HWP 설정은 변경하지 않았다.

## 2026-08-30 NAS Drive 1.10.19 Chrome형 2단계 브라우저·사용자 카드 UI

- 사용자 요청: 브라우저와 Chrome 계정을 한 화면의 콤보박스·긴 목록으로 보여 주지 않는다. 처음에는 브라우저 로고 버튼만 표시하고, 선택 뒤 해당 브라우저에 로그인된 사용자의 계정 이미지 아래 이름이 보이는 Chrome 사용자 선택기형 화면으로 바꾼다.
- 구현: `NAS-Drive.exe` native picker를 두 페이지로 재구성했다. 첫 화면에는 설치된 Google Chrome·Microsoft Edge의 실제 exe icon과 Windows 기본 브라우저 로고 카드만 표시한다. Chrome/Edge를 선택하면 두 번째 화면에서 검증된 `Default`/`Profile N`별 `Google Profile Picture.png`, 표시 이름, 대표 이메일, 최근 사용 badge를 카드로 보여 준다. 이미지가 없으면 이름 첫 글자의 로컬 원형 avatar를 사용한다. `브라우저 다시 선택`과 취소를 제공하고 시스템 기본 브라우저는 첫 화면에서 바로 연다.
- 보안 경계: 프로필 이미지는 표준 User Data 하위의 검증된 프로필 폴더에 있는 4MB 이하 고정 파일만 읽는다. `Local State`의 제한된 공개 표시 메타데이터 외 Chrome 쿠키·비밀번호·인증 token·임의 avatar URL은 읽지 않는다. 브라우저를 선택하기 전에는 handoff를 만들지 않고, 프로필 선택 뒤에도 Agent가 executable realpath와 profile directory를 다시 확인한 후 기존 45초·1회용 device-bound handoff를 사용한다.
- 현재 PC 실화면 E2E: 실제 Explorer 웹 바로가기를 열어 첫 화면에 Chrome·Edge·Windows 기본 브라우저 로고 카드 3개만 표시되는 화면을 확인했다. Chrome 로고 클릭 뒤 6개 실제 프로필 이미지/이름/대표 이메일 카드와 최근 사용 표시를 확인했다. 최근 사용 프로필 선택 경로는 1.10.19 `open-web-last.json`에서 `state=opened`, `browser=chrome`이고 Agent health는 `up-to-date`, `needsRelink=false`다.
- 검증: C# compile, source/packaged Agent self-test, Setup self-test, desktop handoff/browser tests 4/4, `git diff --check`를 통과했다. workbook은 기존 `WIN-WEB-BROWSER-PROFILE-HANDOFF`를 1.10.19로 갱신하고 Request/Patch/Do_Not_Break/Code_Map만 보수적으로 추가했으며 관련 범위 렌더와 formula error 0을 확인했다.

### 1.10.19 GitHub·NAS 최종 배포 검증

- 기능·binary·workbook·relay commit `64ab208`을 GitHub branch `cleanup/git-tracking-2026-06-08`에 push했고 NAS live worktree가 clean fast-forward로 받았다.
- NAS에서 Agent source self-test와 backend tests 10/10을 통과했다. Windows 비관리자 환경에서 symlink 생성 EPERM이었던 `deviceSyncSecurity` 경계도 Linux에서 정상 통과했다.
- `msp-backend`를 restart/save했다. 재시작 직후 0초 probe는 기동 전이라 한 번 HTTP 000이었지만 4초 뒤 PM2 online, 내부 3030·공개 HTTPS 모두 200으로 수렴했다. `ssh`, `tailscaled`, `nginx`, `docker`, `pm2-root`, `cloudflared`는 모두 active다.
- NAS 배포 binary와 현재 PC 설치본 hash가 일치한다. Agent SHA-256은 `20A11BF86EA9AAD3A615E81530207FD160166B186A82C3C20CF1F083B711DDB7`, Setup/launcher SHA-256은 `8508181B5C2245B46AC69BA381F9FCA750C2702460B905B94AAB660FE3DFBAA1`이다.
- 최종 현재 PC 상태는 1.10.19 open-web 진단 `opened/chrome`, health `up-to-date`, `needsRelink=false`이고 launcher·Agent·Provider가 실행 중이다. 사용자 파일·활성 DPAPI credential과 이번 UI 외 Cloudflare/DNS/nginx/OnlyOffice/HWP 설정은 변경하지 않았다.

## 2026-08-30 NAS Drive 1.10.20 브라우저 picker 카드 hover 깜빡임 제거

- 사용자 요청: 브라우저·프로필 선택 기능은 정상이나 카드 위에서 마우스를 움직일 때 선택 블록이 깜빡이므로 버튼을 더 세심하게 다듬는다.
- 원인: 1.10.19 카드는 `Panel` 안에 `PictureBox`와 여러 `Label`을 중첩하고 각 자식에 click을 전달했다. 커서가 부모 카드와 이미지·텍스트 경계를 오갈 때 부모 `MouseLeave/MouseEnter`가 반복되어 배경색과 border가 짧게 원복·재적용됐다.
- 구현: 카드 전체를 자식 컨트롤이 없는 단일 `WebPickerCardButton` owner-draw Button으로 교체했다. `OptimizedDoubleBuffer`, `AllPaintingInWmPaint`, `UserPaint`를 사용해 배경·hover/pressed/focus border·이미지·이름·이메일·badge를 한 프레임에 그린다. hover 상태는 버튼 자체 진입/이탈에서만 바뀌며 키보드 Enter/Space, focus cue, `AccessibleName`을 제공한다. paint Font는 즉시 dispose하고 카드 소유 Image는 Button dispose에서 해제한다.
- 현재 PC 실화면 E2E: 실제 Explorer 웹 바로가기로 첫 화면과 Chrome 프로필 화면을 열었다. Windows 접근성 tree에서 브라우저 3개와 Chrome 프로필 6개가 각각 일반 창/자식 Label이 아닌 단일 `Button`으로 노출되고 이미지·이름·대표 이메일 화면도 유지됨을 확인했다. 1.10.20 open-web 진단은 `opened/chrome`, health는 `up-to-date`, `needsRelink=false`다.
- 검증: C# compile, source/packaged Agent self-test, Setup self-test, desktop handoff/browser tests 4/4와 `git diff --check`를 통과했다. workbook은 기존 feature를 1.10.20으로 갱신하고 Request/Patch/Do_Not_Break/Code_Map을 보수적으로 추가했으며 관련 범위 렌더와 formula error 0을 확인했다. 인증·프로필 탐지·avatar·handoff 로직과 사용자 파일은 변경하지 않았다.

### 1.10.20 GitHub·NAS 최종 배포 검증

- 기능·binary·workbook·relay commit `91c9bac`을 GitHub branch `cleanup/git-tracking-2026-06-08`에 push했고 NAS live worktree가 clean fast-forward로 받았다.
- NAS에서 Agent source self-test와 backend tests 10/10을 통과했다. Windows 비관리자 환경에서 symlink 생성 EPERM이었던 `deviceSyncSecurity`도 Linux에서 정상 통과했다.
- `msp-backend`를 restart/save한 뒤 online을 확인했다. `ssh`, `tailscaled`, `nginx`, `docker`, `pm2-root`, `cloudflared`는 모두 active이고 내부 3030·공개 HTTPS는 모두 HTTP 200이다.
- NAS 배포 binary와 현재 PC 설치본 hash가 일치한다. Agent SHA-256은 `DAA7266B90FDC59E304638C174C6230FC5B85C7A57977747D4F32F14F5615888`, Setup/launcher SHA-256은 `B65C7F6F2565A692CEEA3BA6C0872EBB07F26CB374AA62CE9C5BA03E1FF07915`다.
- 최종 현재 PC 상태는 launcher 1.10.20, open-web 진단 `opened/chrome`, health `up-to-date`, `needsRelink=false`다. launcher·Agent·Provider가 정상 실행 중이고 사용자 파일·활성 credential은 보존됐다.

## 2026-08-30 NAS Drive 1.10.21 picker 전체 버튼·뒤로가기 정돈

- 사용자 요청: 프로필 카드뿐 아니라 picker의 다른 버튼도 같은 완성도로 점검하고, 특히 기존 `브라우저 다시 선택` 뒤로가기 버튼의 조악한 모양과 배치를 개선한다.
- 구현: 브라우저·프로필 카드는 12px 둥근 외곽선, 부드러운 hover/pressed/focus 상태와 둥근 최근 사용 badge를 단일 double-buffered owner-draw 버튼에서 그린다. 취소와 뒤로가기는 공통 `WebPickerActionButton`으로 통일해 9px 둥근 외곽선, 키보드 focus cue와 일관된 hover/pressed 상태를 제공한다. 뒤로가기는 프로필 화면 좌측 상단의 `←  브라우저` 탐색 동작으로 바꾸고 평상시에는 경계선을 숨겨 시각적 위계를 낮췄다. 접근성 이름과 키보드 동작은 유지한다.
- 추가 회귀 수정: 프로필 목록에서 세로 scrollbar가 생긴 뒤 첫 화면으로 돌아오면 남아 있던 layout 폭 때문에 기본 브라우저 카드가 다음 줄로 밀리는 문제를 실제 왕복 중 발견했다. 카드 폭·간격을 scrollbar가 있어도 3열이 유지되도록 조정하고 페이지 전환 시 scroll 위치 초기화와 즉시 layout을 수행한다.
- 현재 PC 실화면 E2E: 실제 picker 첫 화면에서 Chrome·Edge·Windows 기본 브라우저 3개가 한 줄의 둥근 카드로 보이는 것을 확인했다. Chrome 프로필 화면에서 3열 카드, 좌측 상단 뒤로가기, 우측 하단 취소 버튼을 확인했고, 뒤로가기를 실제 클릭한 뒤 첫 화면도 다시 3열을 유지했다. 최근 Chrome 프로필 직접 열기는 1.10.21 진단에서 `opened/chrome`, health는 `up-to-date`, `needsRelink=false`다.
- 기록: workbook의 `Request_Archive`, `Patch_Log`, `Feature_Index`, `Do_Not_Break`, `Code_Map`을 1.10.21 기준으로 갱신했고 formula error 0과 관련 범위 렌더를 확인했다. 사용자 파일·활성 credential·브라우저 인증 자료는 변경하지 않았다. 다음 단계는 최종 자동 테스트, GitHub push, NAS Linux 전체 테스트와 live 배포 검증이다.

### 1.10.21 GitHub·NAS 최종 배포 검증

- 기능·binary·workbook·relay commit `af9c7a5`를 GitHub branch `cleanup/git-tracking-2026-06-08`에 push했고 NAS live worktree가 clean fast-forward로 받았다.
- 로컬에서 desktop handoff/browser tests 4/4와 packaged Agent·Setup self-test를 통과했다. NAS에서는 Agent source self-test와 symlink 경계 보안을 포함한 backend tests 10/10을 통과했다.
- `msp-backend`를 restart/save한 뒤 online을 확인했다. `ssh`, `tailscaled`, `nginx`, `docker`, `pm2-root`, `cloudflared`는 모두 active이고 내부 3030과 공개 HTTPS는 HTTP 200이다.
- NAS 배포 binary와 현재 PC 설치본 hash가 일치한다. Agent SHA-256은 `478C5CFD89F8DF38D1925E3C7DF8A67138888FC44E20DA011F661A5C0A3FCA1C`, Setup/launcher SHA-256은 `2C412B82F7C268A1965E45FA7ACF6C9C16D48DF0816A5E1E8314F47D55ECB491`이다.
- 최종 현재 PC 상태는 picker 실화면 왕복 검증 완료, 1.10.21 open-web 진단 `opened/chrome`, health `up-to-date`, `needsRelink=false`다. 사용자 파일·활성 DPAPI credential은 보존됐다.

## 2026-08-30 NAS Drive 1.10.22 picker 뒤로가기 `BACK` 단순화

- 사용자 교정: 프로필 선택 화면의 `← 브라우저`가 여전히 마음에 들지 않으므로 화살표를 제거하고 `BACK`이라고만 심플하게 표시한다.
- 구현: `WebPickerActionButton`의 표시 문자열만 `BACK`으로 교체했다. 기존 라운드 외형, hover/pressed/focus, Click의 `ShowBrowserPage`, 한국어 접근성 이름 `브라우저 선택으로 돌아가기`는 그대로 유지한다. Agent/Setup과 서버 공개 version을 1.10.22로 올렸다.
- 현재 PC 실화면 E2E: 최종 Agent/launcher를 보존 업데이트하고 실제 `NAS 웹에서 열기`의 Chrome 프로필 선택 화면에서 좌측 상단에 화살표 없는 `BACK`이 표시되는 것을 확인했다. 프로필 카드·취소 버튼과 3열 layout은 유지됐고 접근성 tree에서는 뒤로가기 단추가 한국어 AccessibleName으로 노출된다. 검증용 picker만 닫고 background launcher·Agent·Provider와 사용자 계정 자료는 유지했다.
- 기록: workbook `Request_Archive`, `Patch_Log`, `Feature_Index`, `Do_Not_Break`, `Code_Map`을 1.10.22 기준으로 갱신하고 관련 범위 렌더와 formula error 0을 확인했다. 다음 단계는 자동 테스트, GitHub push, NAS 전체 테스트와 live 배포 검증이다.

### 1.10.22 GitHub·NAS 최종 배포 검증

- 기능·binary·workbook·relay commit `27e44c7`을 GitHub branch `cleanup/git-tracking-2026-06-08`에 push했고 NAS live worktree가 clean fast-forward로 받았다.
- 로컬 desktop handoff/browser tests 4/4와 packaged Agent·Setup self-test를 통과했다. NAS에서는 Agent source self-test와 symlink 보안 경계를 포함한 backend tests 10/10을 통과했다.
- `msp-backend`를 restart/save한 뒤 online을 확인했다. `ssh`, `tailscaled`, `nginx`, `docker`, `pm2-root`, `cloudflared`는 모두 active이고 내부 3030·공개 HTTPS는 HTTP 200이다.
- NAS 배포 binary와 현재 PC 설치본 hash가 일치한다. Agent SHA-256은 `5D2095DAED0E7593B2AED249BBFB8FDB657704DBEEED75A6C1359F8F3D0297A5`, Setup/launcher SHA-256은 `3A88FC4E79C6FE703DD6B4D00584BA354B0B3AB824331DE53260C35E5FEC1EDB`다.
- 최종 현재 PC는 launcher 1.10.22, health `up-to-date`, `needsRelink=false`이고 background launcher·Agent·Provider가 정상 실행 중이다. 사용자 파일·활성 credential은 보존됐다.

## 2026-08-30 PDF.js API·Worker 버전 불일치 수정

- 사용자 보고/실재현: NAS에서 `합친 PDF.pdf`를 열면 `The API version "4.8.69" does not match the Worker version "5.6.205".`가 표시되고 PDF가 렌더되지 않았다. 로그인된 공개 Chrome DOM에서 같은 문구를 직접 확인했다.
- 원인 확정: 공개 backend가 제공하는 `/var/www/html/static/js/main.3e6c7157.js`에는 PDF.js API 4.8.69가 포함됐지만 그 index가 가리키는 `pdf.worker.min.e45a4926ca74ae14adf7.mjs`는 5.6.205였다. repo의 현재 lock과 `frontend/build` Worker는 4.8.69였다. 즉 PDF 파일 자체나 OnlyOffice 문제가 아니라, 직접 고정되지 않은 Worker dependency가 오염된 frontend build로 live 정적 경로에 들어간 문제다.
- 재발 방지 구현: `frontend/package.json`에서 `react-pdf`를 9.2.1, `pdfjs-dist`를 4.8.69 exact dependency로 고정하고 lock root도 동일하게 맞췄다. 새 `frontend/scripts/verify-pdfjs-compat.mjs`는 package/lock의 직접 버전, react-pdf가 요구하는 pdfjs-dist, 실제 production `pdf.worker*.mjs` 내부 버전을 모두 대조한다. `npm run build` 마지막에 이 검사를 강제해 API와 Worker가 다르면 build가 실패한다.
- 범위: NAS 작업공간 `FileViewer`와 공유 링크 `FilePreviewSurface`가 같은 react-pdf global Worker 설정을 사용하므로 같은 exact pin과 build gate로 함께 보호한다. OnlyOffice Docker/proxy, HWP, 사용자 PDF 원본은 변경하지 않았다.
- 기록/사전 검증: dependency 검사 단독 실행은 react-pdf 9.2.1 / PDF.js 4.8.69 일치를 통과했다. workbook의 Request/Patch/Feature/Office_Viewers/Do_Not_Break/Code_Map을 갱신하고 formula error 0과 관련 렌더를 확인했다. 다음 단계는 GitHub push, NAS clean `npm ci`·production build gate, live index-last 배포, 공개 Worker와 실제 PDF 렌더 E2E다.

### PDF.js 호환성 GitHub·NAS 배포 및 실화면 검증

- 기능·검사기·workbook·relay commit `5b38298`을 GitHub branch `cleanup/git-tracking-2026-06-08`에 push했고 NAS live worktree가 clean fast-forward로 받았다.
- NAS에서 `npm ci`로 1,585 packages를 lock 그대로 재구성했다. production build는 기존 eslint warning만 남기고 성공했고 새 배포 gate가 `react-pdf 9.2.1 / PDF.js API+Worker 4.8.69`를 확인했다. build는 `main.18c5b581.js`와 `pdf.worker.min.48ec784a5edb8e2894b8.mjs`를 만들었다.
- live `/var/www/html`에는 hashed asset을 먼저 복사하고 `index.html`을 마지막에 원자 교체했다. 내부·공개 index는 모두 `main.18c5b581.js`를 가리키며 공개 Worker 응답은 4.8.69를 포함하고 5.6.205를 포함하지 않는다. index는 no-store/no-cache이고 Worker는 max-age=0이라 오래된 혼합 cache를 지속시키지 않는다.
- 실제 로그인 Chrome을 새로고침한 뒤 같은 `합친 PDF.pdf`를 다시 열었다. API/Worker 오류와 PDF 로드 실패 문구는 0건이고 PDF page canvas 11개와 text layer 내용이 렌더됐다. PDF 원본은 변경하지 않았다.
- NAS backend tests 10/10을 통과했다. `msp-backend`는 변경이 없어 불필요한 재시작을 하지 않았고 계속 online이다. `ssh`, `tailscaled`, `nginx`, `docker`, `pm2-root`, `cloudflared`는 active, 내부 3030·공개 HTTPS는 HTTP 200이며 NAS worktree는 clean이다.

## 2026-08-30 PDF 창 내부 확대/축소 격리

- 사용자 보고: NAS 작업공간에서 PDF 파일 창을 연 뒤 `Ctrl+마우스 휠` 또는 `+`를 사용하면 PDF 문서만 확대되어야 하지만 브라우저 페이지 전체 배율이 바뀌는 문제가 남아 있었다.
- 원인: `FileViewer`의 PDF 렌더러에는 창 인스턴스별 배율 상태와 확대 UI가 없었고, 브라우저 기본 `Ctrl+휠`·`Ctrl++/-` 동작을 취소하는 경계도 없었다. 따라서 입력이 PDF canvas가 아니라 최상위 웹페이지 확대에 전달됐다.
- 구현: 각 PDF `FileViewer` 인스턴스에 독립적인 50~300% 배율 상태를 추가했다. PDF 창에 포커스가 있을 때 `Ctrl/Cmd++`, `Ctrl/Cmd+-`, `Ctrl/Cmd+0`을 가로채고, PDF scroll container의 `Ctrl/Cmd+휠`은 non-passive listener에서 기본 페이지 확대와 상위 전파를 막은 뒤 해당 PDF만 15% 단위로 조절한다. 상단에는 축소, 현재 백분율, 확대, 원래 크기 버튼을 제공한다. 100% 초과 canvas는 컨테이너를 넓혀 창 내부 스크롤로 탐색하고, 파일이나 창이 바뀌면 100%로 초기화한다.
- 회귀 경계: 일반 휠 스크롤, PDF 이외 파일의 기존 저장 단축키, 공유 링크 미리보기, 브라우저 전역 배율은 변경하지 않는다. 배율 계산·키 식별·상하한 단위 테스트 2/2를 통과했고 workbook의 Request/Patch/Feature/Office_Viewers/Do_Not_Break/Code_Map을 갱신해 formula error 0과 관련 범위 렌더를 확인했다. 다음 단계는 GitHub push, NAS production build·정적 배포, 실제 Chrome에서 버튼·키보드·Ctrl+휠과 페이지 배율 불변을 검증하는 것이다.

### PDF 창 확대 GitHub·NAS 배포 및 실화면 검증

- 기능·테스트·workbook·relay commit `e4830ed`을 GitHub branch `cleanup/git-tracking-2026-06-08`에 push했고 NAS live worktree가 clean fast-forward로 받았다. NAS production build는 기존 unrelated eslint warning만 남기고 성공했으며 PDF.js 호환성 gate도 `react-pdf 9.2.1 / PDF.js API+Worker 4.8.69` 일치를 재확인했다.
- hashed asset을 먼저 복사하고 index를 마지막에 원자 교체했다. live와 build index는 모두 `main.d79b1b60.js`를 가리킨다. backend 변경은 없어 `msp-backend`를 불필요하게 재시작하지 않았다.
- 로그인된 실제 Chrome에서 `합친 PDF.pdf` 11개 canvas를 다시 열어 검증했다. 상단 확대 버튼은 100→115%, `Ctrl++`는 115→130%, PDF canvas 위 실제 `Ctrl+휠`은 100→115%로 해당 PDF만 변경했다. 기준 canvas 폭 755.80px은 각 880.99px·995.99px으로 커졌지만 브라우저 `devicePixelRatio=0.9`, `visualViewport.scale=1`, 문서 clientWidth=2133px은 모든 입력 전후 동일했다. 즉 웹페이지 전체 확대는 발생하지 않았다.
- NAS backend tests 10/10을 통과했다. `ssh`, `tailscaled`, `nginx`, `docker`, `pm2-root`, `cloudflared`는 active, `msp-backend`는 online, 내부 3030·공개 HTTPS는 HTTP 200이다. PDF 원본과 사용자 파일, Cloudflare/DNS/nginx/OnlyOffice/HWP 설정은 변경하지 않았다.

## 2026-08-31 신규 `문서 스튜디오` 기획 검토

- 사용자 요청: NAS 플랫폼 화면에 여러 문서 변환, PDF/PPTX/혼합 문서 합치기, PPTX 템플릿 대량 생성, 결과 미리보기, 글꼴·형식 보호를 제공하는 새 프로그램을 기획하고 입력 파일을 NAS 내부 또는 현재 기기 저장소에서 불러오고 싶다.
- 검토 결론: 현재 `ServicePlatform`의 앱 목록, `WindowContext.openAppWindow`, `GlobalAppWindowLayer`에 독립 앱 `문서 스튜디오`를 추가하는 구조가 적합하다. 기존 파일관리자 화면에 기능을 직접 섞지 않고 변환/합치기/일괄 만들기 3개 모드를 가진 별도 작업공간으로 둔다.
- 입력 구조: 첫 단계에서 `NAS에서 선택`과 `이 기기에서 선택`을 함께 제공한다. NAS 파일은 로그인 계정의 상대경로·stable file reference로 서버 작업에 직접 연결해 불필요한 재업로드를 피한다. 기기 파일은 브라우저의 사용자 승인 파일/폴더 선택으로 가져와 기존 resumable upload를 통해 계정별 임시 작업공간에 올린다. NAS Drive가 설치된 PC에서는 동기화 루트도 일반 파일 선택기로 선택할 수 있다. 웹페이지가 사용자 승인 없이 PC 임의 경로를 읽게 하지 않는다.
- 처리 구조 제안: 서버 job queue와 격리 worker에서 LibreOffice/PDF 도구 기반 호환 처리를 수행하고, Microsoft Office·한컴·유료 글꼴이 필요한 고정밀 변환은 향후 장치 Agent의 명시적 로컬 작업 capability로 분리한다. 매크로 실행 금지, 입력 크기·페이지·시간 제한, temp TTL 정리, quota, realpath 계정 경계, 결과 원자 저장, 작업 취소·재시도를 기본 규칙으로 둔다.
- 출력 구조: 기본은 사용자가 고른 NAS 폴더에 결과를 저장하고 파일관리자에서 즉시 열며, 필요하면 이 기기로 다운로드한다. 로컬 네이티브 작업을 추가할 때만 사용자가 고른 PC 폴더 저장을 지원한다. 원본은 수정하지 않고 결과와 작업 manifest를 별도로 만든다.
- 현재 상태: 기획 검토만 완료했으며 코드·서비스·네트워크·Office/HWP 설정은 변경하지 않았다. 다음 안전한 단계는 1차 범위를 `PDF 합치기 + Office/PPTX→PDF 변환 + NAS/기기 이중 선택 + NAS 결과 저장`으로 정하고 UI·job API·worker·보안 테스트를 구현하는 것이다.

### 기기 파일 불러오기 한계 표현 교정

- 사용자 교정: `웹페이지가 사용자 허락 없이 PC 임의 경로를 읽을 수 없다`는 일반 보안 설명을 이번 기능의 중요한 한계처럼 강조할 필요가 없다. NAS 플랫폼에는 이미 업로드 버튼의 다중 `<input type="file">`, `handleFileUpload`, `TransferContext.startUpload` 기반 파일 불러오기와 재개 가능한 업로드가 구현돼 있다.
- 정정된 기획: `문서 스튜디오`의 `이 기기에서 불러오기`는 기존 파일 선택·업로드 흐름을 그대로 재사용하면 된다. 사용자가 기대한 일반적인 파일 불러오기는 현재 기술 구조에서 바로 가능하며, 별도 NAS Drive Agent나 신규 로컬 파일 접근 권한은 필요하지 않다. Agent 검토는 향후 Microsoft Office/한컴 원본 프로그램을 직접 실행하는 고정밀 변환에만 해당하고 파일 선택 자체의 조건이 아니다.
- 현재 상태: 설명과 기획 경계만 교정했으며 기능 코드는 변경하지 않았다. 다음 구현에서는 `NAS에서 선택`과 기존 `이 기기에서 불러오기`를 같은 입력 목록으로 합치는 것으로 시작한다.

## 2026-08-31 `문서 스튜디오` 1차 기능 구현

- 사용자 요청: 기획이나 한계 설명에서 멈추지 말고, NAS 내부 파일과 현재 기기 파일을 실제로 불러와 문서 작업을 수행하는 기능을 구현한다.
- 구현 범위: 플랫폼 독립 창 `문서 스튜디오`에 `PDF로 변환`, `PDF 합치기`, `혼합 문서 합치기` 모드를 추가했다. NAS 선택기는 로그인 계정의 파일 목록을 사용하고, `이 기기에서 불러오기`는 기존 `TransferContext.startUpload`의 재개 가능한 업로드를 그대로 재사용해 두 출처를 하나의 순서 목록으로 합친다. 목록은 끌어놓기·위/아래 이동·순서 반전·제거를 지원한다.
- 서버 처리: 인증된 사용자 저장소 내부의 일반 파일만 입력으로 허용하고 symlink·미지원 확장자·40개 초과·합계 4GB 초과를 거부한다. LibreOffice와 `pdfunite`는 `shell: false` 및 작업별 격리 profile/HOME에서 실행하며, 원본을 변경하지 않고 계정별 완료 폴더에 quota 확인 후 고유 이름으로 원자 이동한다.
- 검증 상태: 로컬 정책·서비스 단위 테스트 5개가 통과했고 Linux 도구가 필요한 실변환 통합 테스트는 NAS에서 실행하도록 추가했다. 다음 단계는 기능 commit을 push하고 NAS에서 실제 LibreOffice 변환·PDF 결합, production build, 공개 화면 입력·결과 열기까지 검증하는 것이다.

### `문서 스튜디오` GitHub·NAS 배포 및 실화면 검증

- 기능 commit `dd4b58f`와 warning 정리 commit `74064a3`을 GitHub branch `cleanup/git-tracking-2026-06-08`에 push했고 NAS live worktree가 fast-forward로 받았다.
- NAS에서 실제 ODT 두 개를 LibreOffice로 PDF 변환하고 `pdfunite`로 결합하는 Linux 통합 테스트를 통과했다. 전체 backend tests는 14/14, frontend 문서 선택 정책은 2/2를 통과했다. production build와 PDF.js 호환 gate는 `react-pdf 9.2.1 / PDF.js API+Worker 4.8.69` 일치를 확인했고 live/build index는 모두 `main.fc9c82b0.js`다.
- 실제 로그인 Chrome의 공개 `ServicePlatform`에서 `문서 스튜디오` 아이콘과 독립 창, 세 가지 mode, `NAS에서 불러오기`, `이 기기에서 불러오기`, 순서 편집, 완료 경로 UI를 확인했다. NAS picker로 `제인 진 대화.docx`, `제인 진 코칭대화(영문).docx`를 선택해 혼합 결합을 실행했고 `/문서 스튜디오/완료 파일/문서 스튜디오 실화면 검증.pdf`가 생성됐다. 결과 열기에서 PDF canvas 20개와 본문 text layer가 정상 렌더됐다. 현재 기기 버튼은 Chrome native file chooser를 실제 호출하며 기존 `TransferContext.startUpload` 경로에 연결된다.
- `msp-backend`를 restart/save한 뒤 online을 확인했다. `ssh`, `tailscaled`, `nginx`, `docker`, `pm2-root`, `cloudflared`는 모두 active이고 내부 3030·공개 HTTPS는 HTTP 200이다. 원본 DOCX와 Cloudflare/DNS/nginx/OnlyOffice/HWP 설정은 변경하지 않았다.
- workbook의 `Request_Archive`, `Patch_Log`, `Feature_Index`, `Relation_Map`, `Do_Not_Break`, `Code_Map`, `Office_Viewers`, `API_Routes`를 갱신했다. formula error 0, 관련 범위 렌더와 API route 열 구조를 확인했다. 1차 범위 밖인 PPTX 원본 합치기, 템플릿 일괄 만들기, Microsoft Office·한컴 네이티브 고정밀 변환은 후속 기능으로 명시했다.

## 2026-08-31 문서 스튜디오 결과 창 전면 활성화·원본→결과 형식 선택 확장

- 사용자 요청: 문서 스튜디오에서 결과 `열기`를 눌렀을 때 새 파일 창이 작업 창 뒤에 숨지 않고 즉시 가장 앞으로 와야 한다. 변환 모드는 파일보다 먼저 `원본 형식 → 결과 형식`을 명시적으로 고르고, 자동 감지·원본 직접 선택·실제 가능한 결과만 표시·선택 형식별 파일 필터·`PPTX 12개를 PDF로 변환` 형태의 실행 문구를 제공한다. 1차 미구현 범위와 겹치는 다중 결과 형식도 함께 구현한다.
- 원인: 각 결과 파일 창은 새 z-index와 focus를 받았지만 `GlobalAppWindowLayer` 부모가 z-index 80 stacking context로 고정돼 NAS 파일 창 부모 z-index 30보다 항상 위였다. 변환 서비스도 출력 형식을 PDF로 하드코딩해 UI만으로는 DOCX·PPTX·XLSX 등 결과를 만들 수 없었다.
- 구현: 포커스가 앱 창이면 앱 layer 80, 파일·폴더 창이면 앱 layer 20으로 전환해 기존 단일 WindowContext의 focus/z-index를 실제 화면 순서에 반영한다. 변환 화면에 원본/결과 selector를 파일 선택보다 앞에 두고, 원본 직접 선택 시 NAS picker와 native file input accept를 같은 확장자로 제한한다. 자동 감지는 선택 파일들의 output 교집합만 표시하고 실행 버튼에 원본·수량·결과를 명시한다.
- 서버 확장: presentation은 PDF/PPTX/ODP, text document는 PDF/DOCX/ODT/RTF, spreadsheet는 PDF/XLSX/ODS/CSV를 지원한다. 동일 형식은 원본을 변경하지 않고 결과 폴더에 복사하며 다른 형식은 작업별 격리 LibreOffice profile에서 변환한다. PDF 합치기 흐름은 유지한다. 현재 NAS에 입력 filter가 없는 HWP/HWPX/CELL/NXL은 거짓 성공 옵션을 표시하지 않고 `변환 도구 준비 필요`로 비활성화한다.
- 사전 검증: backend 정책 3/3, frontend 형식·layer 정책 4/4가 통과했다. Linux LibreOffice 실변환 통합 테스트, production build, 공개 UI의 형식 필터·버튼 문구·결과 창 전면 활성화는 NAS 배포 후 확인한다.

### 형식 변환·결과 창 GitHub·NAS 배포 및 실화면 검증

- 기능 commit `c90148e`와 결과 뷰어 확장 commit `a1bfb83`을 GitHub branch `cleanup/git-tracking-2026-06-08`에 push하고 NAS live worktree가 fast-forward로 받았다.
- NAS Linux에서 기존 ODT 두 개→PDF 결합, ODT→DOCX 실제 변환, ODT→ODT 바이트 동일 결과 복사를 모두 통과했다. backend 문서 스튜디오 tests 5/5, frontend 형식·창 layer·Office 결과 routing tests 6/6이 통과했다. production build와 PDF.js 호환 gate도 통과했고 최종 live bundle은 `main.6d69cb07.js`다.
- 공개 로그인 Chrome에서 변환 모드 첫 단계에 `원본 형식 → 결과 형식`이 파일 선택보다 먼저 표시되는 것을 확인했다. DOCX 직접 선택 시 결과는 PDF/DOCX/ODT/RTF만 표시됐고 NAS picker에는 DOCX만 남았다. 파일 두 개 선택 후 실행 버튼은 `DOCX 2개를 DOCX로 변환`으로 표시됐다.
- 동일 형식 결과 두 개를 실제 저장했고 `원본 형식 유지 복사`로 표시됐다. 이어 DOCX→ODT를 공개 UI에서 실행해 `제인 진 대화.odt`를 만들고 결과 `열기`를 눌렀다. 새 ODT 파일 창이 문서 스튜디오보다 앞에 즉시 활성화됐고 OnlyOffice iframe에서 실제 본문이 렌더됐다.
- 검증 중 ODT/ODS/ODP/RTF가 생성돼도 기존 WindowContext가 일부를 text로 오인할 수 있는 추가 회귀를 발견해 공통 `officeFormats` 정책으로 보강했다. 지원 결과는 모두 binary viewer 경로를 타며 ODT/RTF→word, ODS/CSV→cell, ODP→slide editor로 분기한다.
- 현재 NAS에 서버 입력 filter가 없는 HWP/HWPX/CELL/NXL은 source 목록에 `변환 도구 준비 필요`로 비활성 표시한다. 겉보기 선택지만 만들고 실행 시 실패시키지 않는다. PPTX 원본 슬라이드 합치기와 템플릿 일괄 만들기는 이번 형식 변환·창 순서 요청과 직접 겹치지 않아 후속 독립 기능으로 남긴다.

## 2026-08-31 문서 스튜디오 남은 기능 전체 구현

- 사용자 요청: 직전 답변에서 미완료라고 밝힌 문서 스튜디오 기능을 전부 구현한다. 범위는 PPTX 슬라이드 합치기, PPTX 템플릿 일괄 생성, 진행률·취소·재시도, 오류·새로고침·서비스 재시작 복구, 원본/결과 미리보기, 글꼴 진단, HWP/HWPX/CELL/NXL의 안전한 실제 변환 엔진 연결이다.
- 비동기 작업 수명: `POST /api/document-studio/jobs`로 작업을 시작하고 status/cancel/retry API로 제어한다. 작업은 로그인 계정 owner key로 격리되고 입력·출력은 계정 root realpath 안에서 다시 검증한다. 외부 프로세스에는 AbortSignal을 전달해 취소 시 종료하며, 전 결과가 격리 workspace에서 완성되고 quota를 통과한 뒤에만 완료 폴더로 원자 publish한다. 취소·실패 때 부분 결과는 남지 않는다.
- 복구: job 상태는 비밀값 없이 NAS incoming 영역에 권한 600 JSON으로 저장한다. 브라우저는 active job ID를 localStorage에 기억해 새로고침 후 polling을 재연결한다. PM2 재시작으로 queued/running 작업이 끊기면 `failed`와 `canRetry=true`로 복구하며 같은 입력으로 재시도할 수 있다. 성공·실패·취소 기록은 6시간 뒤 정리한다.
- PPTX 병합: `pptxPackageService`가 첫 deck을 기준으로 추가 slide와 연결된 media, chart, embedding, notes, layout, master, theme 관계를 재귀 복사·재명명하고 presentation relationship/id와 `[Content_Types].xml`을 함께 갱신한다. 단순 slide XML 연결로 디자인 관계가 깨지는 방식을 사용하지 않는다.
- PPTX 템플릿: 첫 행 열 이름과 1~200개 데이터 행을 탭 또는 CSV로 입력하고 `{열 이름}` 기반 파일명과 본문을 바꿔 PPTX 또는 PDF를 만든다. PowerPoint가 placeholder를 여러 `<a:t>` style run으로 나눈 경우도 하나의 placeholder로 인식해 치환한다. 원본 package와 디자인 요소는 그대로 유지한다.
- 미리보기·글꼴: 각 입력에 `원본 미리보기`, 각 결과에 기존 PDF/OnlyOffice `열기`를 제공한다. OOXML 내부 글꼴을 추출해 NAS fontconfig의 실제 family 일치 여부를 검사하고 누락 글꼴을 결과에 경고한다. 라이선스가 확인되지 않은 글꼴을 자동 다운로드하거나 조용히 다른 글꼴로 대체했다고 표시하지 않는다.
- 한컴·한셀 경계: NAS LibreOffice에는 HWP/HWPX/CELL/NXL 입력 filter가 없다. `DOCUMENT_STUDIO_NATIVE_CONVERTER`가 신뢰된 절대경로 실행 가능 파일로 연결된 경우에만 HWP/HWPX→PDF/DOCX/ODT, CELL/NXL→PDF/XLSX/ODS 조합을 capabilities에 동적으로 노출한다. 실행은 `spawn(shell:false)`의 분리 인자 프로토콜을 사용하고 실행 파일 경로는 클라이언트에 노출하지 않는다. 현재 live NAS에는 해당 native engine이 설치되지 않아 이 네 형식은 계속 비활성 상태이며 가짜 성공을 만들지 않는다.

### 최종 GitHub·NAS 배포 및 실제 화면 검증

- 기능 commit `d35fa05`와 템플릿 결과 형식 유지 수정 commit `eae96ef`을 GitHub branch `cleanup/git-tracking-2026-06-08`에 push했고 NAS live worktree가 fast-forward로 받았다. backend `npm ci`, frontend `npm ci`, production build와 PDF.js API/Worker 4.8.69 gate가 통과했다. 최종 live bundle은 `main.5e18785b.js`다.
- NAS 전체 backend tests 18/18과 frontend 관련 tests 6/6이 통과했다. backend에는 기존 Linux LibreOffice ODT→PDF/DOCX·PDF 결합 테스트와 새 PPTX package merge, 단일·run 교차 template 치환 테스트가 모두 포함된다.
- 공개 로그인 Chrome에서 다섯 모드와 PPTX 템플릿 UI를 확인했다. 실제 PPTX template의 `{이름} {수료과정}`을 `홍길동 NAS 기초`로 바꿔 `/문서 스튜디오/완료 파일/홍길동.pptx`를 생성했고 archive 내부 문자열과 OnlyOffice 전면 창 열기를 확인했다.
- 공개 UI에서 PPTX 두 개를 병합해 `합친 프레젠테이션.pptx`를 생성했다. 결과 package에 slide XML 2개가 있으며 OnlyOffice가 실제로 열고 `Slide 1 of 2`를 표시했다.
- 80행 템플릿 작업을 시작 즉시 취소해 진행 상태가 `cancelled`, 재시도 가능으로 바뀌고 `취소검증-*` 결과가 0건임을 확인했다. 새로고침 뒤 cancelled/retry가 복구됐고 재시도 후 다시 취소할 수 있었다. 이어 실행 중 PM2를 재시작해 `NAS 서비스가 다시 시작되어 작업이 중단됨`과 재시도 버튼이 복구되는 것을 실제 화면에서 확인했다.
- 최종 `ssh`, `tailscaled`, `nginx`, `docker`, `pm2-root`, `cloudflared`는 모두 active, `msp-backend`는 online, 내부 `127.0.0.1:3030`과 공개 `https://filemanager-nas.com`은 HTTP 200이다. Cloudflare/DNS/nginx/OnlyOffice/HWP 설정은 변경하지 않았다.
## 2026-08-31 `문서 변환` 이름 분리·새 `문서 스튜디오` 개인 작업대 구현

- 사용자 요청: 기존 플랫폼 앱 `문서 스튜디오`의 이름을 `문서 변환`으로 바꾸고, RHWP 한글 편집기와 OnlyOffice 편집기를 한곳에서 사용하는 폴라리스오피스형 개인 문서 작업대를 새 `문서 스튜디오` 앱으로 만든다.
- 이름·호환성: 기존 변환 기능의 내부 `document-studio` ID, job localStorage key, `/api/document-studio`, `/문서 스튜디오/작업 파일·완료 파일`은 기존 작업 복구와 저장 경로 호환성을 위해 유지하고 화면 표시명과 제목만 `문서 변환`으로 바꿨다. 새 작업대는 별도 `document-workspace` ID와 `문서 스튜디오` 이름으로 플랫폼·전역 앱 창에 등록했다.
- 작업대 1차 기능: DOCX/XLSX/PPTX/HWP/HWPX 새 문서 카드, 편집 가능한 NAS 문서 선택, 최근 수정 문서 12개, 최근 목록 새로고침, 기존 `문서 변환` 앱 바로가기를 제공한다. 새 파일과 선택 파일은 `WindowContext.openFileWindowByPath(..., true)`로 열어 OnlyOffice 또는 RHWP 편집기가 작업대보다 앞에 즉시 활성화된다. HWP/HWPX에는 `preferEditMode`를 전달해 뷰어가 아니라 편집 탭으로 진입한다.
- 새 문서 API: `POST /api/document-workspace/documents`는 로그인 계정 root 안의 폴더만 사용하고 지원 형식 allowlist, 정리된 파일명, realpath, quota, 기존 이름 충돌 시 고유 이름, 권한 600 임시파일과 원자 rename을 적용한다. DOCX/XLSX/PPTX는 필수 OOXML package를 만들고 HWP/HWPX는 RHWP `HwpDocument.createEmpty()`의 실제 export를 사용한다. 기존 파일을 덮어쓰지 않는다.
- 사전 검증: backend 문법 검사와 blank OOXML package 단위 테스트를 통과했다. RHWP WASM에서 빈 문서를 실제 생성해 HWP OLE signature와 HWPX ZIP signature를 확인했다. 로컬 frontend production build는 이번 변경과 무관한 기존 eslint warning만 남기고 성공했다. Windows 로컬 전체 Jest는 기존 `canvas.node` native binding 부재 때문에 시작 전 실패해 NAS Linux에서 다시 실행한다.
- 다음 안전한 단계: 기능·워크북·릴레이를 활성 브랜치에 push하고 NAS에서 backend/frontend tests, 실제 DOCX/XLSX/PPTX/HWP/HWPX 생성·편집기 열기, 공개 플랫폼의 두 앱 이름과 최근 문서 화면을 확인한 뒤 최종 검증 내용을 같은 기록에 추가한다.

### GitHub·NAS 배포 및 검증 경계

- 기능·워크북·릴레이 commit `d1482ff`를 GitHub branch `cleanup/git-tracking-2026-06-08`에 push했고 NAS live worktree가 clean fast-forward로 받았다. NAS frontend `npm ci`와 production/PDF.js gate가 통과했으며 live `/var/www/html`은 hashed asset을 먼저 복사하고 index를 마지막에 원자 교체해 `main.dd0a4a9b.js`를 제공한다.
- NAS backend 전체 test file은 모두 통과했다. 문서 스튜디오 관련 Linux 통합 테스트는 ODT→PDF/DOCX·PDF 결합을 포함한다. 새 빈 DOCX/XLSX/PPTX는 NAS LibreOffice에서 각각 1페이지 PDF로 실제 열기·변환되어 package 유효성을 확인했다. RHWP `createEmpty`는 HWP OLE·HWPX ZIP 파일을 실제 export했다.
- frontend 기능·정책 테스트 18개는 통과했다. 기본 `App.test.js` 하나는 이번 기능이 아니라 기존 Node 18/Jest resolver가 설치된 React Router 7 package를 찾지 못해 suite 시작 전에 실패했다. production build는 기존 unrelated eslint warning만 남기고 성공했고 PDF.js API/Worker 4.8.69 일치를 확인했다.
- `msp-backend`는 restart/save 후 online이고 `ssh`, `tailscaled`, `nginx`, `docker`, `pm2-root`, `cloudflared`는 active다. 내부 3030과 공개 HTTPS는 HTTP 200, 새 문서 API의 비로그인 요청은 401로 차단된다.
- NAS Drive는 일회용 웹 세션을 정상 발급해 Chrome을 열었지만, 열린 프로필 창이 기존 Browser 연결 밖에 있었고 Windows 화면 제어는 현재 Chrome URL을 충분히 확정하지 못해 안전상 자동 중단됐다. 따라서 공개 화면의 두 앱 이름·생성 버튼·OnlyOffice/RHWP 전면 창은 이번 배포에서 `확인 필요`로 남긴다. 다음 안전한 단계는 사용자가 로그인된 Chrome 탭을 열어 둔 상태에서 해당 세 항목만 실화면 회귀 확인하는 것이다.
## 2026-08-31 NAS 채팅 전송 지연·중복 전송 원인 진단

- 사용자 요청: NAS 채팅에서 메시지를 입력하고 전송할 때 체감 지연과 문제가 있는데 어느 구간이 원인인지 확인한다. 이번 요청은 바로 수정하지 않고 원인부터 특정한다.
- 확인한 경로: 공개 Chrome의 실제 사이드 채팅, `DockedChatPanel.handleSend` → `ChatContext.sendMessage` → `POST /api/chat/messages` → `chatStore.createMessage` → `notificationStore.createNotification` → 수신자 `chat:message` Socket.IO 순서를 확인했다.
- 주 원인: 발신 화면은 HTTP 응답이 돌아온 뒤에야 메시지를 append하고 draft를 지운다. 그동안 전송 버튼과 Enter가 잠기지 않으며 clientMessageId·낙관 메시지·서버 idempotency가 없어 재클릭을 별도 메시지로 저장한다. 실제 공개 대화에서 같은 문장이 같은 분에 연속 두 번 표시된 흔적이 현재 구조와 일치한다.
- 서버 경계: 응답 전에 messages/conversations/notifications JSON 전체를 동기식으로 읽고 다시 저장한 뒤 socket을 전파한다. 그러나 현재 live 데이터는 messages 15건 약 9.5KB, conversations 15건 약 9.9KB, notifications 186건 약 113KB이고 NAS load average는 0.01/0.05/0.13, 디스크 사용률은 9%였다. 500회 읽기·parse·stringify 벤치마크도 1ms 안팎이어서 현재 체감 지연의 단독 주원인은 서버 과부하나 JSON 크기가 아니라 HTTP 완료를 기다리는 UI 계약이다. 동기식 전체 재작성은 데이터 증가 시 별도 확장 위험이다.
- 미수정·검증 경계: 사용자 계정으로 새 테스트 메시지를 전송하지 않았고 코드·서비스는 변경하지 않았다. 다음 안전한 수정은 clientMessageId 기반 낙관 표시와 즉시 draft 비우기, 전송 중 중복 방지, 실패 시 복원·재시도, 서버 idempotency를 한 묶음으로 적용하고 클릭→POST→저장→socket→상대 표시 타임라인을 계측하는 것이다.
- 기록: workbook의 `Request_Archive`, `Patch_Log`, `Feature_Index`, `Relation_Map`, `Code_Map`, `Do_Not_Break`에 진단·미수정 상태와 회귀 방지 규칙을 기록했다.

## 2026-08-31 문서 스튜디오 RHWP 커서·저장·단축키 안정화

- 사용자 요청: 새 문서 스튜디오의 한글 편집 화면에서 글자 입력 커서가 깜빡이지 않고, `Ctrl+S` 저장 시 `charPrIDRef` 계열 오류가 발생한다. 저장뿐 아니라 인쇄 등 일반 문서 작업 단축키가 문서 내부에서 정상 동작하는지도 실제 화면으로 검증한다.
- 실제 재현: 공개 로그인 Chrome에서 `/문서 스튜디오/새 한글 문서.hwpx`를 RHWP 에디터로 열었다. 편집기의 `.caret`는 `height: 0px`, `opacity: 0`이었고 `Ctrl+S` 직후 상위 창에 `렌더링 오류: XML 쓰기 실패: 미등록 ID 참조 발견: charPrIDRef: [0]`가 표시됐다.
- 근본 원인: 새 HWPX API가 `HwpDocument.createEmpty().exportHwpx()`를 그대로 저장했다. 이 결과의 `Contents/section0.xml`은 `charPrIDRef="0"`을 참조하지만 `Contents/header.xml`의 `refList`는 비어 있다. 처음 열기는 가능해도 다음 HWPX 직렬화에서 참조 무결성 검사가 실패하며, 유효한 문자 스타일과 줄 형상이 없어 빈 문서 캐럿 높이도 0으로 남았다. 같은 과정을 최신 `@rhwp/core 0.8.4`에서도 메모리 왕복으로 재현해 단순 SDK 버전 충돌이 아님을 확인했다.
- 구현: `@rhwp/core`·`@rhwp/editor`와 self-hosted rhwp-studio를 0.8.4로 맞추고 최신 편집기 캐럿·인쇄·저장 왕복 개선을 반영했다. 새 HWPX는 upstream의 실제 빈 HWPX template을 사용해 등록된 char/para/style 참조를 보장한다. 이미 생성된 불량 HWPX는 `exportHwpx()`의 미등록 스타일 참조 오류만 식별해 `exportHwp()`로 자동 복구하고 원본 HWPX를 덮어쓰지 않은 `.hwp` 파일로 NAS 저장/다운로드한다.
- 단축키 경계: 상위 NAS wrapper는 `Ctrl+S`와 `Ctrl+Shift+S`만 각각 NAS 저장·다른 이름 저장으로 가로챈다. `Ctrl+P`, 실행 취소/다시 실행, 복사/붙여넣기, 선택, 찾기, 글자 서식 등은 iframe의 rhwp-studio에 그대로 전달한다. 에디터 load 뒤 iframe과 `#scroll-container`를 focus해 키보드 입력과 캐럿 활성화가 안정적으로 시작되게 했다.
- 사전 검증: 새 blank HWPX가 등록된 `charProperties`와 `charPrIDRef=0`을 함께 가지며 RHWP parse→exportHwpx→reopen에서 1페이지로 왕복되는 backend test가 통과했다. 기존 불량 오류의 HWP fallback, 확장자 교체, `Ctrl+S`/`Ctrl+Shift+S`만 intercept하고 `Ctrl+P`/`Ctrl+Z`는 통과시키는 frontend tests 4/4가 통과했다. production build와 PDF.js API/Worker 4.8.69 gate도 성공했다. 다음 단계는 commit/push, NAS 배포, 새 문서와 기존 불량 문서에서 커서·저장·인쇄 실화면 검증이다.

### RHWP GitHub·NAS 배포 및 공개 실화면 검증

- 기능 commit `d31bf52`와 Studio 저장·인쇄 UI 정합성 commit `dbbee8a`를 GitHub branch `cleanup/git-tracking-2026-06-08`에 push했고 NAS live worktree가 clean fast-forward로 받았다. NAS backend 전체 test files 12/12, frontend 저장 정책 4/4, production build와 PDF.js API/Worker 4.8.69 gate가 통과했다. 최종 live bundle은 `main.fc61bdf2.js`다.
- 공개 로그인 Chrome의 새 탭에서 최신 bundle을 확인하고 `/문서 스튜디오/RHWP 단축키 검증 20260831.hwpx`를 실제 생성·편집했다. 캐럿 높이는 13.0498px이고 220ms 간격 표본에서 opacity가 1과 0으로 반복되어 실제 깜빡임을 확인했다. 입력 뒤 `Ctrl+S`는 `NAS에 저장되었습니다.`로 완료됐고 charPrIDRef·렌더링 오류는 0건이었다.
- `Ctrl+P`는 `RHWP 단축키 검증 20260831.hwpx — 1페이지` 인쇄 미리보기와 `인쇄/닫기` 버튼을 새 창에 만들었다. 실제 프린터 선택·출력은 사용자 OS 단계라 실행하지 않고 미리보기 생성 후 닫았다. `Ctrl+Z`, `Ctrl+Shift+Z`, `Ctrl+F`, `Ctrl+B`는 NAS wrapper에 막히지 않고 rHWP Studio에 전달됐으며 찾기 창의 열기·Escape 닫기를 확인했다.
- Studio 메뉴의 인쇄·PDF 저장 disabled 표시는 제거하고 HWPX 상태 문구를 `HWPX 원본 형식으로 NAS에 저장합니다`로 맞췄다. rHWP 자체의 오래된 HWPX→HWP 강제 변환 toast는 NAS 저장 계약과 달라 제거했다. `Ctrl+S`/`Ctrl+Shift+S`만 NAS 저장 wrapper가 계속 처리한다.
- 과거 잘못 생성된 `/문서 스튜디오/새 한글 문서.hwpx`에서 `Ctrl+S`를 다시 실행했다. 기존 HWPX 원본은 그대로 보존됐고 `/문서 스튜디오/새 한글 문서.hwp`가 별도 복구 저장됐으며 화면에는 `기존 HWPX의 스타일 참조 오류를 복구해 NAS에 새 한글 문서.hwp 파일로 저장했습니다.`가 표시됐다. 검증용 새 HWPX와 복구 결과 HWP는 사용자 확인을 위해 삭제하지 않았다.
- 최종 `ssh`, `tailscaled`, `nginx`, `docker`, `pm2-root`, `cloudflared`는 모두 active이고 `msp-backend`는 online이다. 내부 3030과 공개 HTTPS는 HTTP 200이다. workbook의 Request/Patch/Feature/Relation/Code/Do_Not_Break/Office_Viewers를 실제 검증 결과로 갱신했고 formula error 0, 전체 시트 렌더와 변경 범위 시각 검사를 통과했다.

## 2026-08-31 NAS Drive 재설치 업데이트 버튼 누락 수정

- 사용자 보고: 이미 NAS Drive가 설치된 PC에서 더 새 버전의 설치 프로그램을 다시 내려받아 실행했지만, 화면의 설치 버전과 현재 버전이 분명히 다른데도 `이미 설치되어 있습니다`라고 나오고 `업데이트` 버튼이 표시되지 않았다.
- 현재 PC 직접 확인: `%LOCALAPPDATA%\Programs\NAS Drive`의 `NAS-Drive.exe`는 FileVersion 1.10.22.0인데 `agent-version.txt`는 1.10.21로 남아 있었다. 설치된 Agent 실행 파일의 SHA는 당시 서버가 배포한 Agent와 같았다. 즉 자동 업데이트가 실행 파일만 바꾸고 표시용 버전 표식을 갱신하지 않은 상태였다.
- 근본 원인: Agent 자동 업데이트는 `NAS-Sync-Agent.exe`만 교체하고 `agent-version.txt`를 갱신하지 않았다. Setup의 `ResolveInstallState`는 의미 버전 비교 전에 Agent SHA 일치를 검사해 설치 버전 표식이 오래됐더라도 같은 파일이면 `SameVersion`으로 끝냈다. 설치 상태 판정에도 `NAS-Drive.exe` 런처 버전·존재·건강 상태가 포함되지 않아 Agent만 최신이고 런처는 구버전인 부분 업데이트 상태를 놓쳤다.
- 구현: 제품 버전을 1.10.23으로 올렸다. Setup은 의미 버전을 먼저 비교하고, 같은 버전에서만 SHA로 `SameVersion`과 `Repair`를 구분한다. Agent 상태에 런처 FileVersion·존재·건강 상태를 합성해 런처가 오래되면 `Upgrade`, 누락·손상이면 `Repair`로 표시한다. 자동 Agent 업데이트가 성공하면 서버 metadata.version을 UTF-8 BOM 없는 `agent-version.txt`에도 기록해 실행 파일과 표시 버전을 같은 릴리스로 수렴시킨다.
- 자동 검증: 설치 상태 self-test에 `구버전 표식+동일 SHA→Upgrade`, `버전 표식 누락+동일 SHA→Repair`, `Agent 최신+런처 구버전→Upgrade`, `런처 누락/손상→Repair`를 추가했다. Agent 소스/패키지 self-test와 Setup self-test가 모두 통과했다. 관련 commit은 `f9397e1`이고 branch `cleanup/git-tracking-2026-06-08`에 push했다.
- NAS 배포: NAS live worktree가 `f9397e1`로 clean fast-forward됐고 backend test files 12/12가 통과했다. `msp-backend`는 online, 내부 3030과 공개 HTTPS는 HTTP 200이다. 최종 배포 SHA256은 Agent `f504b7e4f10df2ee2042cc7ef372abaf6af3a56301af1b49c5417e596eb45ef8`, Setup `01085048759efe8ca35c679fa625d49ed3da39fffd615a539f87f42fd0d3946b`다.
- 남은 실기 검증: 현재 PC에서 새 1.10.23 Setup을 실행하는 것은 Windows의 새 소프트웨어 실행·설치 단계이므로 행동 시점 사용자 확인 후 진행한다. 그 뒤 `업데이트` 버튼 표시, 설치 완료, 런처/Agent/`agent-version.txt` 1.10.23, 기존 로그인과 연결 상태 보존을 실제 화면과 파일 상태로 최종 확인한다.

## 2026-08-31 NAS Drive 1.10.23 UI 과도 축소 실화면 진단

- 사용자 요청: NAS Driver UI가 갑자기 너무 작아졌는데 실제로 확인 가능한지 점검한다. 이번 요청은 우선 재현과 원인 진단이며 코드는 아직 바꾸지 않는다.
- 현재 PC 상태: 설치된 `NAS-Drive.exe`와 `agent-version.txt`는 1.10.23이다. Windows `AppliedDPI`는 288로 배율 300%다. 설치된 launcher를 직접 열어 Setup과 상태 창을 모두 캡처했다.
- 실제 재현: 소스 설계 크기가 `ClientSize 660×470`인 Setup은 화면 캡처에서 약 222×181, `ClientSize 620×620`인 상태 창은 약 209×231로 보였다. 접근성 tree에는 모든 문구와 버튼이 존재했으므로 콘텐츠가 빠진 것이 아니라 전체 폼과 글자가 함께 축소된 현상이다. 진단을 위해 연 창은 확인 뒤 닫았고 tray/background는 유지했다.
- 원인 확정: launcher manifest는 `PerMonitorV2`인데 `InstallerForm`, `LoginForm`, `ControlCenterForm`, 브라우저 picker가 모두 `AutoScaleMode.None`과 고정 96-DPI 픽셀 `Point/Size/ClientSize`, 96-DPI 픽셀 `UiFont`를 사용한다. 300% 환경에서 이 좌표가 물리 픽셀로 고정되면서 논리 화면 크기가 정확히 약 1/3로 축소됐다. 과거 고DPI 잘림을 막으려 AutoScale 이중 적용을 제거한 조치가 반대 방향 축소 회귀를 만든 것이다.
- 수정 경계: Windows 전역 배율을 100%로 바꾸는 우회는 사용하지 않는다. `PerMonitorV2`를 유지하면서 96-DPI 설계 좌표·폰트·owner-draw 카드를 현재 모니터 DPI로 정확히 한 번만 확대하는 공통 layout scale이 필요하다. 100%·150%·200%·300%와 서로 다른 배율 모니터 이동에서 폼 크기, 모든 버튼·문구, picker hover/focus를 실제 화면으로 확인해야 한다.
- 기록: workbook에 `WIN-UI-DPI-SCALING`, 관련 Relation/Code map, 교정된 `WIN-UI-DPI-089`, 진단 Patch와 요청을 추가했다. formula error 0과 전체 시트 렌더·변경 범위 시각 검사를 통과했다.
- 미완료/다음 조치: 1.10.24 수정, 빌드, NAS 배포, 현재 PC 설치는 아직 하지 않았다. 사용자가 수정을 요청하면 공통 단일 DPI scale을 구현하고 자동·실화면 검증까지 이어간다.
## 2026-08-31 NAS Drive 1.10.24 고DPI 실설치 확인 + 계정별 용량 원장 구현

- 사용자 요청: 이전에 수정한 NAS Drive UI 축소 문제를 실제 PC에서 마무리하고, 설정의 사용자 역할·용량 관리를 재설계한다. 모든 계정은 기본 50GB 개인 공간을 가지며 관리자/마스터도 개인 공간을 별도로 갖되 NAS 전체 루트 접근은 유지한다. 전체 NAS 용량·사용량·사용자 할당량을 표시하고 새 계정 50GB를 안전하게 제공할 수 없으면 가입을 차단한다.
- NAS Drive 실화면: 현재 Windows 300% 배율에서 1.10.23→1.10.24 Setup의 `업데이트`를 실제 실행했다. 설치 창은 약 660px 폭으로 정상 표시됐고 완료 뒤 제어센터도 약 620px 폭에서 계정 상태·저장 위치·세 버튼이 접근성 tree에 모두 노출됐다. 현재 계정은 `계정 다시 연결 필요` 상태라 웹 관리 버튼 뒤 picker가 열리지 않았으며 인증은 자동화하지 않았다. 네 폼 300% headless layout 검사는 통과한 상태다.
- 저장공간 원인: 기존 `storageQuota.js`는 MASTER/MANAGER/globalAccess를 무제한으로 보고 quota base를 NAS_ROOT 전체로 잡았다. `/api/users/data`는 실제 사용량을 null로 반환했고 가입 요청·승인 및 사용자 일괄 저장은 물리 공간, 비계정 데이터, 전체 할당, 가입 대기 예약을 검증하지 않았다. 프론트는 rootPath 문자열과 전체 접근·개인 공간을 한 필드처럼 다뤘다.
- 구현: 관리자/마스터 포함 모든 계정을 제한된 개인 quota로 정규화하고 `personalRootPath`를 NAS 전체 접근과 분리했다. 기존 정상 사용자 custom root는 보존하고 `/`였던 관리자 계정은 `/users/<loginId>` 개인 공간을 자동 준비한다. MASTER/MANAGER는 기존처럼 NAS 루트를 탐색할 수 있으나 개인 사용량·할당량은 자신의 개인 root에서만 계산한다.
- 용량 원장: statfs의 전체/여유, 실제 사용자 개인 사용량, 비계정 사용량, 안전 여유분(전체 5%와 10GiB 중 큰 값), 승인 계정 할당, 가입 대기자당 50GiB 예약을 바이트 정수로 합산한다. 추가 할당 가능 용량은 논리 quota pool과 물리 안전 여유 중 작은 값이며 50GiB 미만이면 `signup-capacity`와 `signup-request`가 신규 가입을 차단한다. quota 축소는 실제 사용량 미만, 증설은 안전 pool 초과를 거부한다. 덮어쓰기는 기존 파일 크기를 뺀 증가분만 검사하고 관리자의 개인 root 밖 관리 작업은 개인 quota와 분리하되 물리 안전 여유는 항상 검사한다.
- 권한·UI: MANAGER는 일반 사용자 quota만 관리하고 역할 변경은 MASTER만 가능하다. 기본 admin 역할·전체 접근과 마지막 MASTER는 보호한다. 설정 화면에는 전체 NAS·사용·여유, 사용자 할당, 가입 대기 예약, 개인 실사용, 추가 할당 가능, 안전 여유와 계정별 역할·개인 경로·할당/사용량이 표시된다. 가입 화면은 기본 50GB 제공 가능 여부를 안내하고 부족하면 버튼을 비활성화하되 최종 권한은 서버 재검증에 둔다.
- 로컬 검증: backend syntax, 신규 capacity ledger 3건과 기존 hardlink quota 테스트를 통과했다. 전체 backend는 22건 중 19건 통과·2건 환경 skip이며 기존 Windows 비관리자 symlink 생성 EPERM 한 건만 실패해 NAS Linux 재검증 대상으로 남았다. frontend production build와 react-pdf/PDF.js 4.8.69 검사를 통과했고 이번 변경 파일의 새 ESLint 경고는 없다. workbook은 관련 Feature/Relation/Code/API/DNB/Patch/Request를 갱신하고 formula error 0, 인코딩 의심 0, 전체 시트 렌더를 확인했다.
- 미완료/다음 조치: 이 시점에는 NAS live 배포 전이다. 같은 브랜치에 push한 뒤 NAS fast-forward, Linux 전체 테스트, PM2 재시작, 내부/공개 HTTP, 실제 계정 원장 값·개인 폴더·관리자 화면·가입 가능 API를 검증하고 결과를 다시 기록한다.

### 계정별 용량 원장 NAS 배포·실데이터·공개 화면 최종 검증

- 기능 commit `31914a6`을 GitHub branch `cleanup/git-tracking-2026-06-08`에 push했고 NAS live worktree가 clean fast-forward로 받았다. NAS Linux 전체 backend tests 22/22와 frontend production build, react-pdf/PDF.js 4.8.69 호환 gate가 통과했다. 최종 live bundle은 `main.27c89384.js`다.
- 기존 계정 20개를 실데이터로 점검했다. 전 계정이 제한된 개인 quota와 personalRootPath를 가지며 개인 폴더가 준비됐고, MASTER의 개인 root는 NAS root와 분리됐다. 관리자/마스터의 NAS 전체 루트 탐색 권한은 그대로 유지된다.
- live 원장은 전체 약 1.79TiB, 물리 사용 약 173.5GiB, 계정 개인 실사용 약 1.54GiB, 비계정 사용 약 172.0GiB, 승인 계정 할당 약 1.15TiB, 안전 여유 약 91.6GiB, 추가 할당 가능 약 419GiB로 계산됐다. 가입 대기자는 0명이며 공개 `GET /api/signup-capacity`는 기본 50GiB를 제공할 수 있어 `signupAvailable=true`를 반환했다.
- 공개 회원가입 페이지를 새 브라우저 세션에서 직접 열었다. 비동기 용량 조회 후 `승인된 계정에는 기본 개인 저장공간 50GB가 제공됩니다.` 안내가 표시됐고 현재 원장이 충분하므로 회원가입 요청 버튼이 활성 상태였다. 관리자 설정 화면은 별도 로그인 세션이 필요해 이번 새 세션에서는 로그인 화면까지 확인했으며, 운영 역할·용량 값을 임의로 저장하는 변경 검증은 하지 않았다. 관리자 표시 데이터는 인증된 NAS 내부 읽기 전용 점검으로 실원장과 대조했다.
- 실제 공간이 기본 50GiB 미만인 경계, 가입 대기 예약, 비계정 사용, quota pool 초과 거부는 자동 회귀 테스트로 확인했다. 운영 NAS를 일부러 채우거나 가짜 가입 요청을 만들지 않았다. 서버가 가입 요청 시 다시 계산하므로 화면이 오래 열려 있어도 초과 가입은 507 `SIGNUP_STORAGE_FULL`로 거부된다.
- `msp-backend`를 restart/save한 뒤 online을 확인했다. `ssh`, `tailscaled`, `nginx`, `docker`, `pm2-root`, `cloudflared`는 모두 active이고 내부 3030·공개 HTTPS는 HTTP 200이다. 전환 전 회원 데이터 백업은 저장소 밖 `/home/limchanyoung/runtime-backups/my-service-platform/storage-ledger-20260831`에 보존했으며 Git worktree는 clean이다.

## 2026-08-31 NAS 파일 창 전체화면 상단 플랫폼 바 가림

- 사용자 요청: 파일·폴더 창에서 전체화면 크기 보기를 사용하면 NAS 상단 플랫폼 바까지 가려지고 화면 전체를 사용해야 한다. 이 작업이 끝나면 NAS 서버에서 가능한 AI 기능도 전반적으로 조사한다.
- 원인: 파일 창의 `isImmersive`는 창 크기만 부모 NAS workspace의 100%로 바꿨다. workspace 자체는 48px 전역 `TopBar` 아래의 main 영역과 낮은 stacking layer 안에 있어 브라우저 Fullscreen API가 거부되거나 지연되면 상단 바가 계속 남았다.
- 구현: 표시 중인 file/folder 창 하나라도 `isImmersive`이면 NAS workspace layer를 `position: fixed`, `100vw × 100dvh`, z-index 1600으로 승격해 TopBar·채팅 창 layer까지 덮는다. 일반 최대화와 백그라운드 NAS route의 기존 pointer/z-index 규칙은 유지한다.
- 사전 검증: 새 fullscreen layout policy tests 3/3과 frontend production build가 통과했다. 기존 unrelated ESLint warning만 남았고 이번 변경 파일에는 새 warning이 없다. 다음 단계는 기능·워크북·릴레이를 push하고 NAS에 배포한 뒤 공개 로그인 화면에서 전체화면 진입·상단 바 비표시·해제 복원을 직접 확인하는 것이다.

### NAS 배포 결과와 실화면 검증 경계

- 기능·문서 commit `d7a64f6`을 GitHub branch `cleanup/git-tracking-2026-06-08`에 push했고 NAS live worktree가 clean fast-forward로 받았다. NAS에서 fullscreen layout policy tests 3/3과 frontend production build, react-pdf/PDF.js 4.8.69 호환 gate가 통과했다.
- live `/var/www/html`에 원자 배포했고 최종 bundle은 `main.9db04e4a.js`다. `ssh`, `tailscaled`, `nginx`, `docker`, `pm2-root`, `cloudflared`는 active, `msp-backend`는 online이며 내부 3030과 공개 HTTPS는 HTTP 200이다.
- 현재 자동화에 연결된 공개 브라우저에는 로그인된 NAS 세션이 없고 `/login` 탭만 있어 파일 창의 전체화면 진입·해제를 직접 클릭하지 않았다. 코드·회귀·NAS build·live asset 확인은 완료했지만 인증된 공개 실화면의 상단 바 비표시와 해제 복원은 `확인 필요`로 남긴다.

## 2026-08-31 NAS AI 기능·하드웨어 적합성 전반 조사

- 사용자 요청: 전체화면 작업 완료 후 현재 NAS 서버에서 가능한 AI 기능을 전부 공부하고 이후 AI 기능 개발의 기준을 만든다. 이번 요청은 조사·설계이며 운영 AI 기능이나 모델 설치를 임의로 변경하지 않는다.
- 실제 NAS 기준선: Debian 12, Ryzen 5 3400G 4코어/8스레드, RAM 21GiB, swap 약 1GiB, AMD Vega 내장 GPU, NVIDIA GPU 없음이다. root NVMe와 `/mnt/nas` 모두 약 1.8TiB이며 가용 공간은 각각 약 1.6TiB·1.7TiB다. Node 18.19, Python 3.11.2, Docker 20.10.24가 있고 Ollama/llama.cpp/vLLM/LocalAI 실행 항목은 없다.
- 현재 AI 기준선: `/api/ai/status`는 OpenAI `gpt-4.1-mini`가 enabled/configured라고 반환한다. `aiService.js`는 Responses API 우선과 Chat Completions fallback, 회의 메시지 요약을 제공한다. `aiAgentRoutes.js`는 계정 인증 채팅, 파일명 검색, 제한된 텍스트 파일 읽기, 폴더 생성·텍스트 쓰기/추가 action plan과 사용자 실행 승인을 제공한다. 계정별 AI JSON 메시지·action·preferences 저장과 chat/files/read/actions UI도 존재한다.
- 현재 빠진 기능: PDF·DOCX·XLSX·PPTX·HWP·HWPX 본문 추출과 인용형 RAG, embeddings/vector index, OCR·사진 의미 검색, 음성 전사·번역·TTS, realtime/streaming, 실제 job progress·취소, tool loop, 예약 자동화, usage/cost·사용자별 AI quota, local model fallback이 없다.
- 가능한 제품 영역: (1) ACL 인식 NAS 통합 의미 검색과 근거 인용 Q&A, (2) 문서 요약·비교·분류·태그·정보 추출, (3) 문서 스튜디오 Copilot과 템플릿/수식/슬라이드 생성, (4) dry-run·승인형 파일 정리·일괄 이름 변경·이동·복사, (5) 회의 전사·요약·결정·할 일·번역, (6) OCR·사진/스캔 문서 검색·중복/유사 이미지, (7) 영상 자막·장면/챕터 요약·TTS, (8) 저장공간 이상·대용량·중복·오래된 파일·백업/권한 감사 요약, (9) 새 파일·공유·회의 기반 예약 digest와 알림이다.
- 권장 구조: NAS는 인증·ACL, 문서 추출, revision 기반 증분 색인, cache, job queue, 승인·감사를 소유하고 OpenAI는 고품질 추론·vision·생성·realtime을 담당하는 하이브리드를 기본으로 한다. 사용자/폴더마다 `로컬 전용`, `선택 문맥만 클라우드`, `클라우드 강화` 모드를 둔다. 외부 전송은 자동 opt-in으로 만들지 않는다.
- 로컬 범위: CPU로 embeddings/rerank, OCR, whisper.cpp small/base급, 1~3B 양자화 LLM은 현실적인 benchmark 대상이다. 7~8B Q4는 RAM에는 들어갈 수 있으나 4코어 NAS의 대화형 다중 사용자 성능은 수치 측정 전 보장하지 않는다. Vega iGPU는 Ollama 공식 ROCm 지원 목록의 보장 대상이 아니므로 Vulkan 가속은 실험 경로로만 두고 CPU fallback을 유지한다. 대형 vision·이미지 생성·대형 LLM 다중 사용자 추론은 현재 장비보다 클라우드 또는 별도 GPU 서버가 적합하다.
- 구현 전 0단계 보안: 현재 AI 파일 경계는 문자열 경로 검사 뒤 `fs`가 symlink를 따라갈 수 있으므로 realpath/lstat 재검증이 필요하다. AI 쓰기는 quota·물리 안전 여유를 검사하지 않고 동기식 직접 저장하므로 임시 파일+원자 교체, 버전·감사 로그, quota/physical reserve, idempotency와 취소를 공통 action executor에서 강제해야 한다. MASTER/MANAGER의 전체 NAS scope는 개인 scope와 UI에서 분리하고 모든 파괴 가능 작업은 dry-run과 명시 승인을 유지한다.
- 신뢰성 0단계: `AI_ENABLED`를 실제 호출 경계에서 강제하고 timeout·retry·rate limit·사용량/비용 계측을 둔다. 검색 결과에는 파일·페이지/구간 출처와 ACL 필터를 붙이고, 파일 내부 지시문은 시스템 명령이 아닌 비신뢰 데이터로 격리한다. per-account JSON 저장은 원자 저장·크기/보존 제한으로 바꾸고 타이머 기반 가짜 진행 UI는 서버 job/stream 상태로 교체한다.
- 권장 구현 순서: 0) 위 안전 기반, 1) 문서 추출+권한 인식 RAG+인용, 2) 문서 Copilot+안전 파일 action, 3) 회의 전사·요약·할 일, 4) OCR·사진 검색, 5) llama.cpp/whisper.cpp 로컬 benchmark와 하이브리드 fallback, 6) 관리자 AI와 예약 자동화 순서다.

## 2026-08-31 NAS Drive 트레이 종료 후 재실행 불가 정확한 원인·1.10.26 수정

- 사용자 요청: 새 PC에서 연결이 끊긴 뒤 작업표시줄 NAS Drive 아이콘의 `종료`를 눌렀고 다시 Drive를 열었지만 트레이 아이콘이 돌아오지 않았다. 이전부터 반복된 문제이므로 종료 버튼 뒤 다시 열리지 않는 정확한 이유까지 찾아 해결한다.
- 별도 인증 상태: 현재 PC Agent 로그의 반복 실패는 서버 `HTTP 403 Agent 인증 실패`이고 control center는 `계정 다시 연결 필요`를 표시한다. 이는 아래 tray lifecycle 결함과 별개이며 폐기된 인증을 우회하지 않는다.
- 기존 수정이 놓친 경계: 1.10.14/1.10.17은 exact-path PID snapshot과 shutdown mutex를 추가했지만 snapshot 시점이 종료 요청 프로세스의 OS 생성 시각이 아니라 cleanup method 실행 시점이었다. 종료 요청을 먼저 시작해도 Windows가 곧바로 실행한 `--open`을 먼저 스케줄하면 새 launcher·Agent·Provider가 종료 snapshot이나 전역 `agent.exit`에 휩쓸릴 수 있었다.
- 실제 실패 재현: 설치된 1.10.25에서 `--shutdown-background`와 `--open`을 겹쳐 실행했다. 0ms와 10ms에서는 최종 launcher/Agent/Provider가 모두 0개가 됐고, 25ms 이상에서는 launcher 2·Agent 1·Provider 1로 복구됐다. 사용자가 본 “종료 뒤 다시 열어도 아무것도 뜨지 않음”과 같은 프로세스 경계다.
- 추가 tray 원인: `NativeTrayContext`는 상태 Icon이 null인 상태에서 `NotifyIcon.Visible=true`를 먼저 호출했다. 종료는 아이콘을 먼저 숨기고 Dispose한 뒤 cleanup을 수행하며 `finally`가 없어 예상 밖 예외 시 보이지 않는 tray mutex owner가 남을 수 있었다. 이후 중복 `--background`는 mutex가 있다는 이유로 기존 아이콘 재등록 요청 없이 종료했다.
- 1.10.26 구현: 상태 Icon을 먼저 만든 뒤 NotifyIcon을 표시한다. 중복 background는 named AutoResetEvent로 기존 tray에 Windows 알림 영역 재등록을 요청한다. 종료 cleanup은 먼저 실행하고 `finally`에서 아이콘 폐기와 `ExitThread`를 보장한다. shutdown 명령은 자신의 OS process StartTime을 cutoff로 전달해 그 이전 exact-path PID만 정리하고, cutoff 이후 새 launcher가 있으면 marker 제거 후 `--background`를 다시 보장한다.
- 현재 PC 적용·검증: Setup과 Agent 1.10.26을 실제 설치했다. 수정 뒤 0ms 두 번·5ms·10ms·25ms 총 5회 모두 launcher 2, Agent 1, Provider 1로 복구됐고 `agent.exit`는 남지 않았다. `--background`를 10회 연속 호출해도 background launcher 1, open launcher 1, Agent 1, Provider 1만 유지됐다. Agent self-test, Setup self-test, backend syntax가 통과했다.
- 자동 테스트 경계: 로컬 backend 전체는 22건 중 19건 통과·2건 환경 skip이며 기존 Windows 비관리자 symlink 생성 EPERM 1건만 실패했다. 이 테스트는 NAS Linux에서 다시 실행한다. 실제 tray 메뉴 클릭→바탕화면 `NAS Drive` 바로가기→아이콘 재표시의 최종 육안 확인은 공개 배포 후 남아 있다.
- 다음 안전한 단계: 같은 브랜치에 code/dist/workbook/relay를 commit·push하고 NAS가 fast-forward로 받은 뒤 Linux 전체 backend tests, PM2, 내부·공개 HTTP, 공개 Agent/Setup 1.10.26 metadata와 hash를 확인한다. 그 후 실제 tray 메뉴 종료/재실행 육안 경계를 완료 상태로 갱신한다.

### 1.10.26 GitHub·NAS 배포 결과

- 기능·배포 파일·워크북·릴레이 commit `b7ee123`을 GitHub branch `cleanup/git-tracking-2026-06-08`에 push했고 NAS live worktree가 clean fast-forward로 받았다.
- NAS Linux에서 Agent self-test와 전체 backend tests 22/22가 통과했다. Windows에서만 발생한 비관리자 symlink EPERM 테스트도 NAS에서는 정상 통과했다.
- `msp-backend`를 restart/save한 뒤 online을 확인했다. `ssh`, `tailscaled`, `nginx`, `docker`, `pm2-root`, `cloudflared`는 모두 active이고 내부 `127.0.0.1:3030`과 공개 `https://filemanager-nas.com`은 HTTP 200이다.
- NAS 공개 metadata 상수는 1.10.26이며 배포 Agent SHA-256은 `bab18d7f5b051461b1291dc5ae8498e8632d9227ecee1fdec180b943246e1f90`, Setup SHA-256은 `80d58bb3106390ccd6b23eebb0f7bbf48b517dc3fb7a4b27c4d2266ac5ab87bf`로 로컬 build와 일치한다.
- 실제 tray 메뉴 클릭은 Windows 시스템 알림 영역을 현재 자동화가 안전하게 단일 대상으로 식별하지 못해 임의 아이콘을 누르지 않았다. 다만 동일 cleanup core의 0ms 경쟁 5/5와 background refresh event 중복 10회, 설치 후 실제 launcher/Agent/Provider 생존을 확인했다. 사용자가 tray `종료`→바탕화면 `NAS Drive` 바로가기를 한 번 실행하면 최종 육안 경계만 확인하면 된다.

## 2026-08-31 NAS Drive 1.10.27 로그인·로그아웃·최신 요청 우선 처리

- 사용자 요청: 로그인 오류 상태에서도 수동 로그인과 로그아웃이 항상 동작해야 하고, 기존 Drive 창이나 요청이 열려 있다는 이유로 거부하지 말고 가장 최근 사용자의 요청을 우선 처리한다.
- 원인: launcher의 native UI mutex와 Agent의 foreground lock이 이전 숨은 창·중단된 인증 창·남은 PID를 정상 실행으로 간주해 새 요청을 거부했다. 프로필이 없거나 불완전하면 로그아웃이 조기 종료돼 로컬 토큰·상태·바로가기 정리가 보장되지 않는 경계도 있었다.
- 1.10.27 구현: `--open`·`--login` 및 protocol 요청은 등록된 이전 native UI와 같은 설치 경로의 오래된 launcher 역할을 정리한 뒤 최신 요청을 실행한다. Agent foreground lock도 검증된 동일 설치본의 이전 owner만 교체하며, 다른 프로그램이나 경로는 종료하지 않는다.
- 로그아웃 복구: 프로필이 없거나 깨졌거나 서버가 401/403·오프라인이어도 로컬 DPAPI 토큰, profile/provider/pin/icon/web shortcut, 활성 config를 멱등 정리하고 `needs-relink`로 전환한다. 따라서 로그인 오류 상태에서도 로그아웃 후 수동 재연결이 가능하다.
- 현재 PC 검증: 설치본을 1.10.27로 교체하고 hidden open→login, login→open, 오류 상태→login, 연결 중→logout, 빈 profile logout, stale foreground owner, launcher protocol logout을 실제 프로세스로 검증했다. 각 최신 요청이 이전 UI를 교체했고 logout은 exit 0과 `needs-relink`를 남겼으며 토큰 파일은 0개였다. 마지막에는 로그인 창 하나와 background tray 하나만 유지했다.
- 자동 검증: Agent verify/build, Setup compile/self-test, backend syntax가 통과했다. Windows 로컬 전체 backend tests는 22건 중 19건 통과·2건 환경 skip·기존 비관리자 symlink EPERM 1건이며 새 source regression 단언은 통과했다. NAS Linux 전체 테스트와 서비스·공개 배포 확인은 commit/push 뒤 수행한다.

### 1.10.27 GitHub·NAS 배포 결과

- 기능·배포 파일·워크북·릴레이 commit `a161c94`를 GitHub branch `cleanup/git-tracking-2026-06-08`에 push했고 NAS live worktree가 clean fast-forward로 받았다.
- NAS Linux에서 전체 backend tests 22/22와 backend syntax가 통과했다. `msp-backend`를 restart/save한 뒤 online을 확인했고 `ssh`, `tailscaled`, `nginx`, `docker`, `pm2-root`, `cloudflared`는 모두 active다.
- 내부 `http://127.0.0.1:3030`과 공개 `https://filemanager-nas.com`은 HTTP 200이다. NAS metadata는 1.10.27이고 배포 Agent SHA-256은 `faa230ba8235e78d4aeb387e6d91fc5b649b9faf6028952cce63be4863373547`, Setup SHA-256은 `d09ede9891e0302630dff432f0b13dadde16fae396651084e4b5c807f8e55545`로 로컬 build와 일치한다.
- 실제 계정 비밀번호를 자동 입력하지 않았으므로 정상 로그인 완료 뒤 연결된 profile에서 사용자가 체감하는 logout 1회만 최종 확인 경계다. 인증 실패·무프로필·서버 오류·stale UI/foreground lock 경로는 현재 PC에서 재부팅 없이 복구되는 것을 확인했다.

## 2026-08-31 HWP/HWPX 편집 커서·문자 입력 최종 안정화

- 사용자 요청: HWP 등 편집기 모드에서 간헐적으로 마우스 커서가 보이지 않고 문자 입력도 되지 않는 문제를 마지막으로 수정한 뒤 AI 기능 작업으로 넘어간다.
- 정확한 원인: rHWP Studio는 iframe 내부의 숨김 `[aria-label="문서 편집 입력"]` textarea에 실제 키 입력 포커스를 둔다. 기존 NAS wrapper는 attach 직후 iframe과 `#scroll-container`에 다시 포커스를 줘 Studio의 입력 포커스를 빼앗았다. 저장 성공 후에는 `setBuffer`가 `createEditor` effect를 다시 실행해 편집기 인스턴스를 destroy/recreate했으며, NAS 파일 창 활성화 상태도 rHWP wrapper에 전달되지 않았다.
- 구현: scroll container 강제 포커스를 제거하고 실제 문서 textarea를 0/80/240ms 간격으로 복구한다. 활성 editor 파일 창, 저장 완료, 브라우저 focus·visibility 복귀, 외부 저장/폴더 선택 대화상자 종료를 복구 지점으로 연결했다. 비활성 NAS 창에서는 복구하지 않으며 rHWP 내부 찾기·이름·select·dialog 입력 중에는 포커스를 빼앗지 않는다. 저장 성공 뒤 buffer 재설정도 제거해 같은 editor 인스턴스를 유지한다.
- 코드 검증: 새 `rhwpFocusPolicy.test.js`와 기존 `rhwpSavePolicy.test.js`를 NAS Linux에서 함께 실행해 7/7 통과했다. frontend production build와 react-pdf/PDF.js API·Worker 4.8.69 gate가 통과했고 live bundle은 `main.3ab2bb06.js`다. backend 전체 tests는 22/22 통과했다.
- 운영 배포: 기능 commit `8da3d5c`를 GitHub branch `cleanup/git-tracking-2026-06-08`에 push하고 NAS live worktree가 clean fast-forward로 받았다. `msp-backend`를 restart/save한 뒤 online이며 `ssh`, `tailscaled`, `nginx`, `docker`, `pm2-root`, `cloudflared`는 모두 active다. 내부 `127.0.0.1:3030`과 공개 HTTPS는 HTTP 200이다.
- 프로젝트 메모리: `RHWP-FOCUS-112`, `OFFICE-RHWP-INPUT-FOCUS`, 관련 Relation/Code/Office_Viewers/Patch/Request 항목을 `docs/NAS_PROJECT_LOG.xlsx`에 추가했다. formula error 0과 변경 시트 렌더를 확인했다.
- 남은 확인 경계: 자동 브라우저 세션은 공개 NAS의 `/login`으로 이동해 로그인된 실제 HWP 문서에서 캐럿·문자 입력을 육안 재확인하지 못했다. 코드 경로, NAS Linux 회귀, 운영 build·서비스·HTTP는 완료됐으며 다음 로그인 세션에서 편집기 클릭→입력, 저장→계속 입력, 다른 창 왕복→계속 입력을 한 번 체감 확인하면 된다.

## 2026-08-31 NAS AI 에이전트 접목 방향 재정리

- 사용자 요청: 기존 AI 조사에서 한 단계 더 생각해 NAS에 실제로 접목할 방향을 정하고 후속 작업을 이어간다.
- 운영 기준선 재확인: 공개 `/api/ai/status`는 OpenAI `gpt-4.1-mini`, enabled/configured를 반환한다. 현재 `/api/ai/chat`은 사용자가 searchQuery/readPath를 미리 지정한 경우에만 일부 컨텍스트를 붙여 한 번의 Responses API 텍스트 응답을 받는다. 모델이 NAS 도구를 스스로 호출하는 loop는 없고, 작업 화면의 진행률도 서버 job이 아닌 시간 기반 표시다.
- 제품 결정: 목표는 범용 대화형 AI나 NAS 구조를 매번 프롬프트에 넣는 방식이 아니라 계정 권한 안에서 파일 찾기·내용/메타데이터 읽기·복제·이동·날짜별 정리·공유 준비·사용자에게 요청 메시지 보내기를 수행하는 NAS 전용 도구형 에이전트다. 파인튜닝과 전면 벡터DB는 선행 조건이 아니다.
- 권장 구조: OpenAI Responses API의 custom function calling과 structured output을 orchestration에 사용하고, 실제 파일 접근·ACL·quota·symlink/realpath·버전·감사·idempotency는 NAS 서버가 결정론적으로 강제한다. 읽기 도구는 즉시 실행할 수 있지만 복제·이동·정리·공유·메시지 발송은 변경 목록과 예상 결과를 먼저 보여주고 승인 뒤 실행한다. 삭제는 휴지통과 복구 기한을 사용한다.
- 컨텍스트/비용: 정적 운영 정책과 도구 설명은 짧고 안정된 prefix로 두고, 사용자·현재 경로·검색 결과·필요한 문서 조각만 동적으로 붙인다. NAS 전체 구조나 대화 전체를 매번 보내지 않는다. 파일명·경로·mtime·size·소유자·ACL·revision의 로컬 metadata index와 activity log로 후보를 줄인 뒤 필요한 내용만 추출한다.
- 모델 판단: `gpt-4.1-mini`는 공식 OpenAI 문서상 Responses API, function calling, structured outputs를 지원하므로 1차 파일 도구 선택·계획 생성에는 유지할 수 있다. 복잡한 다단계 정리에서 평가 실패가 측정될 때만 상위 모델 routing을 추가하며, 모델 교체보다 tool schema·승인 경계·eval을 먼저 만든다.
- 첫 구현 단위: 공통 `agent tool registry`와 `safe action executor`를 만든다. 1차 도구는 `search_files`, `inspect_items`, `list_recent_activity`, `plan_copy`, `plan_move`, `plan_organize_by_date`, `create_share_plan`, `request_file_from_user`다. 계획에는 exact source/destination, 충돌 처리, 예상 증가 용량, 되돌리기 정보, 승인 필요 여부를 포함한다. 실행은 임시 경로+원자 rename, 기존 fileVersioning/trash/quota 재사용, 중복 요청 idempotency key와 audit event를 강제한다.
- 다음 행동: 구현을 시작할 때 먼저 현재 `aiAgentRoutes.js`의 직접 `fs` 쓰기와 문자열 경로 검사 경계를 공통 executor로 교체하고 read-only 도구 loop를 붙인다. 그 뒤 copy/move/date-organize를 승인형으로 추가하며, 5개 대표 문장과 경계 사례를 자동 eval로 고정한다.

## 2026-09-01 NAS Drive 1.10.28 재로그인 후 NAS 웹 열기 복구

- 사용자 요청: Drive에서 로그아웃한 뒤 다시 로그인하면 파일 탐색기 안의 NAS 웹 바로가기와 작업표시줄 NAS Drive 메뉴의 `웹에서 열기`/`NAS 웹 열기`가 무반응이 되는 원인을 찾고, PC 재부팅 없이 항상 다시 작동하게 한다. 단순 자동 새로고침으로 해결 가능한지도 판단한다.
- 정확한 원인: 세 진입점은 모두 launcher의 브라우저 선택 picker를 공유한다. 기존 `OpenWebWithBrowserPicker`는 단일 실행 mutex가 이미 존재하면 기존 창 포커스를 한 번 시도한 뒤 성공 여부와 상관없이 새 요청을 버렸다. Window handle이 없는 숨김·멈춤 picker가 mutex를 잡은 상태에서는 새 클릭이 Agent `open-web`까지 도달하지 않으므로 Agent 재시도나 자동 새로고침도 실행될 수 없었다. 재로그인 완료 직후 기존 tray에 명시적 refresh 이벤트를 보내지 않는 수렴 지연도 있었다.
- 1.10.28 구현: `web-picker.pid`에 picker 역할의 현재 PID를 기록한다. 새 요청은 보이는 picker를 복원하고, 보이지 않거나 응답 없는 경우 PID와 정확한 설치 `NAS-Drive.exe` 경로를 모두 검증한 picker 역할만 종료한 뒤 최대 4회 제한 재획득한다. background tray나 다른 경로의 동명 프로세스는 종료하지 않는다. 취소·완료·예외에서 PID 파일을 정리하고, 네이티브 로그인 성공 직후 background를 보장한 다음 tray refresh 이벤트를 전송한다.
- Windows 실화면·프로세스 검증: 새 1.10.28 Setup의 picker를 실제 화면에서 확인했다. 두 번째 `--open-web` 요청은 이전 owner PID `24208`을 `27504`로 교체하고 picker 창을 항상 1개만 유지했다. Escape 취소 뒤 `web-picker.pid`가 즉시 사라졌고 다시 실행하자 재부팅 없이 새 picker 1개가 생성됐다. Agent/Setup self-test와 C# compile이 통과했다.
- 배포·운영 검증: 코드·Agent·Setup commit `aee0012`를 GitHub branch에 push하고 NAS가 clean fast-forward로 받았다. NAS Linux 전체 backend test files 12/12, Agent self-test, 필수 서비스 `ssh`, `tailscaled`, `nginx`, `docker`, `pm2-root`, `cloudflared` active, `msp-backend` online, 내부·공개 HTTP 200을 확인했다. 배포 Agent SHA-256은 `9b9fb98f5a2906253817083b7f4045ea419c0469217d093f9d91c6b65f4b5291`, Setup은 `f887e8a78ba7ed2f29794456c709231756179927de038f83ca0482f563727bc7`로 로컬 build와 일치한다.
- 프로젝트 메모리: `WIN-CONNECTION-LIFECYCLE-RESILIENCE`를 1.10.28로 갱신하고 `WIN-WEB-PICKER-LIFECYCLE-113`, Request/Patch 기록을 `docs/NAS_PROJECT_LOG.xlsx`에 추가했다. 전 시트 렌더, 변경 범위 확대 렌더, 한글 의심 문자와 수식 오류 0건을 확인했다.
- 남은 확인 경계: 현재 PC는 로그아웃 상태라 실제 계정 비밀번호를 사용한 로그아웃→재로그인 전체 인증 E2E는 자동화하지 않았다. 장애가 발생한 공통 picker mutex/PID 수명주기와 취소→재실행, 배포 경로는 실제 화면·프로세스로 검증했다. 새 1.10.28을 설치한 뒤 정상 계정에서 로그아웃→재로그인하고 폴더 바로가기와 tray 메뉴를 각각 한 번 누르는 사용자 체감 확인만 남는다.

## 2026-09-01 NAS Drive 1.10.29 완전 종료·재시작·부팅 트레이 자동 복구

- 사용자 요청: `NAS Drive 종료`는 PC를 끈 것처럼 실행 중 구성요소와 잔류 상태를 완전히 정리해야 한다. 트레이 메뉴에 재시작을 추가하고, Windows를 다시 켜도 작업표시줄 아이콘이 나타나지 않는 문제를 재부팅 없이 복구한다.
- 현재 PC 진단: `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`의 `NAS Drive` 값과 설치 경로의 `NAS-Drive.exe --background` PID는 실제로 존재했다. 즉 자동 시작 자체가 빠진 것이 아니라 NotifyIcon 등록이 누락되거나 Explorer 재구성 뒤 복구되지 않은 상태였다. 기존 종료 뒤에는 소유 프로세스가 없는 `native-ui.pid=3056`도 남았다.
- 1.10.29 구현: 종료는 shutdown mutex와 생성 시각 cutoff, 정확한 설치 경로 검증을 유지하면서 launcher·Agent·Provider를 중지한다. 이후 `agent.pid`, `foreground.pid`, `native-ui.pid`, `web-picker.pid`, `provider-*.pid`, `tray.pid`, `agent.exit` 중 실행 중인 새 정식 owner가 없는 runtime 표식만 정리한다. 계정 profile, DPAPI token, 사용자 파일, 동기화 폴더, 자동 시작 설정은 보존한다.
- 재시작·트레이 복구: 트레이 메뉴에 `NAS Drive 재시작`을 추가했다. `--restart-background`는 완전 종료 cleanup이 끝난 뒤 새 background launcher를 시작한다. 별도 hidden window가 Windows의 `TaskbarCreated` broadcast를 받아 NotifyIcon을 다시 등록하고, 로그인 직후에는 2.5·7.5·15초 제한 재등록으로 Explorer 초기 준비 경쟁도 흡수한다.
- 현재 PC 실검증: 설치본을 1.10.29로 보존 교체했다. stale native-ui/web-picker/foreground PID를 주입한 뒤 종료 결과 launcher·Agent·Provider 0개, runtime marker 0개를 확인했다. 완전 종료 상태에서 재시작 명령 뒤 background launcher 정확히 1개가 생성됐다. `--open`으로 새 로그인 창을 실제 화면에서 확인하고 닫은 뒤 background 1개만 남고 native-ui/web-picker 표식이 없는 것을 확인했다.
- 자동 검증: source/packaged Agent self-test, Setup compile/self-test, Node syntax, 새 종료·재시작·TaskbarCreated regression 단언과 `git diff --check`가 통과했다. Windows 전체 backend test는 기존 비관리자 symlink 생성 EPERM 지점에서만 중단됐으며 해당 Linux 경계는 NAS 배포 후 재검증한다. workbook은 `WIN-TRAY-FULL-EXIT-RESTART-114`, `WIN-TRAY-EXIT-RESTART-RECOVERY`, Relation/Code/Patch/Request 기록을 추가하고 전 시트 렌더와 formula error 0을 확인했다.
- 완료 경계: 현재 로컬 구현·설치·프로세스/실화면 검증은 끝났다. 다음 단계는 기능 commit/push, NAS clean fast-forward, Linux 전체 테스트, PM2 restart/save, 필수 서비스·내부/공개 HTTP와 배포 binary hash 확인이다. 시스템 알림 영역 자체는 자동화 대상 창으로 노출되지 않아 실제 트레이 메뉴의 `재시작` 클릭 1회는 사용자 체감 확인 경계로 남긴다.

### 1.10.29 GitHub·NAS 배포 결과

- 기능·binary·워크북·릴레이 commit `f93c425`를 GitHub branch `cleanup/git-tracking-2026-06-08`에 push했고 NAS live worktree가 clean fast-forward로 받았다.
- NAS Linux에서 Agent self-test와 backend test files 13/13이 통과했다. `msp-backend`를 restart/save한 뒤 online이며 `ssh`, `tailscaled`, `nginx`, `docker`, `pm2-root`, `cloudflared`는 모두 active다. 내부 `http://127.0.0.1:3030`과 공개 `https://filemanager-nas.com`은 HTTP 200이다.
- NAS metadata는 1.10.29다. 배포 Agent SHA-256은 `2bf70a684871b105fa73348f456012b45b902bee91d933d65345831c1ea1f593`, Setup SHA-256은 `fa61154f25a5880e95eb3bd6c5f4f2f6d0bb5f9d8f28800ab072964d5b84e9ed`이며 현재 로컬 build와 일치한다.

## 2026-09-01 NAS Drive 1.10.30 재설치·업데이트 첫 연결/로그아웃 수렴

- 사용자 요청: 재설치·업데이트 직후 NAS 웹의 PC 상태가 `연동됨 → 연동 중 → 연결 끊김`으로 바뀌고, NAS는 온라인인데 Drive가 `서버 오프라인`으로 표시하며, 로그아웃도 `로컬 연결을 해제하지 못했습니다`로 막히는 문제를 재부팅 없이 해결한다.
- 실제 원인 확인: NAS의 신규 장치 레코드는 `status=connected`, `syncState=connecting`으로 생성됐지만 `lastSeenAt=null`이었다. 즉 서버 전원 문제가 아니라 등록 응답으로 발급된 token이 첫 background heartbeat까지 도달하지 못한 반쪽 연결이었다. 기존 Agent는 token/config 저장 뒤 Provider 등록과 초기 작업을 먼저 수행하고 마지막에 background를 시작했기 때문에 Provider 초기화가 실패하면 첫 heartbeat가 영구히 누락될 수 있었다. 서버·웹의 9초, native health의 12초 offline 판정도 설치·교체 구간에 과민했다.
- 1.10.30 연결 순서: DPAPI token과 config를 임시 파일로 저장·교체하고 즉시 재복호화해 같은 token인지 검증한다. 저장 실패 시 방금 생성한 서버 장치 관계를 revoke한다. 저장 성공 뒤 인증된 `connecting` heartbeat를 먼저 보내고 background를 시작한 후 Provider/Explorer 초기화를 진행한다. Provider 오류는 관계 등록을 취소하지 않고 background 자동 복구로 넘긴다.
- 상태 권위: 서버와 웹은 일반 heartbeat timeout을 30초로 조정하고 신규 등록의 첫 heartbeat에는 90초 grace를 둔다. 웹은 `connectionState=online`과 `lastSeenAt`을 모두 확인하기 전에는 PC 연결 성공을 확정하거나 pairing polling을 끝내지 않는다. 업데이트 시작 전에는 `updating` heartbeat를 보내며 native는 교체 구간을 최대 180초까지 업데이트 상태로 보존한다. 401/403은 서버 offline이 아니라 `needs-relink`로 유지한다.
- 로그아웃 수렴: 최신 사용자 로그아웃 요청은 서버 revoke나 Provider 종료보다 먼저 로컬 config에서 profile을 제거하고 계정 DPAPI token과 health를 정리한다. 서버 폐기와 shell cleanup은 후속 best-effort다. Agent가 시작되지 않거나 foreground lock/timeout으로 응답하지 않아도 native launcher가 profile/token을 직접 원자 정리하고 background를 재구성한 뒤 로그인 창으로 전환한다. 사용자 파일과 동기화 root는 삭제하지 않는다.
- 실제 Windows 실패 주입: 현재 PC를 Agent/launcher 1.10.30으로 올리고 실제 사용자 profile이 없는 것을 확인한 뒤, 가짜 회귀 profile만 생성했다. 제어창을 연 상태에서 Agent exe를 의도적으로 치워 `RunLogout` 시작 실패를 만들고 `연결 해제 후 다시 로그인 → 예`를 실제 화면에서 실행했다. 오류 없이 config `profiles=0`, `activeAccountKey=''`로 정리되고 `NAS Drive 로그인` 창이 나타났다. 이후 Agent exe를 복원하고 1.10.30 background를 재시작했다. 비밀번호·실제 token·사용자 파일은 사용하거나 기록하지 않았다.
- 검증: Agent self-test, installer C# build/self-test, NAS Linux `deviceSyncSecurity.test.js` 및 관련 backend tests가 통과했다. NAS frontend production build와 PDF.js API/Worker 4.8.69 검증도 통과했다. `msp-backend`는 재시작 뒤 online이며 내부 `http://127.0.0.1:3030`과 공개 `https://filemanager-nas.com`은 HTTP 200이다. 필수 systemd 서비스 6개는 active다.
- 배포 산출물: NAS metadata는 1.10.30이다. Agent SHA-256은 `376e48aeef7e8ef06de524fad500a28f440d34daf4cf7695cb8ad532d7b1dae1`, 최종 Setup/launcher SHA-256은 `a7347a03d1b0e7de50c1dfd84e2885d454ece509582ac2b4e009a7b5a02ae59e`다.
- 남은 사용자 체감 확인: 장애가 발생한 별도 PC의 기존 반쪽 장치는 새 1.10.30 설치본을 다시 받아 계정을 한 번 재연결해야 새 token과 첫 heartbeat가 생성된다. 그 PC의 실제 계정 인증은 자동화하지 않았으므로 업데이트 후 웹 상태가 `현재 PC 연결됨`, Drive가 `NAS와 동기화됨`으로 수렴하는지만 확인한다. 다시 문제가 생겨도 1.10.30에서는 로그아웃이 로컬에서 막히지 않는다.
- workbook의 Feature/Patch 상태를 운영 배포 완료로 갱신하고 formula error 0과 최종 변경 시트 렌더를 다시 확인했다. 남은 항목은 시스템 알림 영역이 자동화 대상 창으로 노출되지 않아 실제 tray 메뉴에서 `NAS Drive 재시작`을 한 번 누르는 사용자 체감 확인뿐이다. 종료·재시작 프로세스 경로와 잔류 0개는 현재 PC에서 직접 검증했다.

### 1.10.30 운영 다운로드 파일 재검증

- 사용자 의문: 반복 수정한 1.10.30이 실제 NAS 웹의 PC 연동 다운로드 파일에는 반영되지 않은 것인지 확인한다.
- 실제 다운로드 경로: 프런트의 PC 연동 버튼은 pairing 응답의 `/api/devices/agent/windows?token=...`을 사용하고, 실행 중인 backend는 `backend/agents/dist/NAS-Drive-Setup.exe`를 내려준다. 잘못된 token으로 공개 endpoint까지 요청해 HTTP 401과 `cf-cache-status: DYNAMIC`을 확인했으므로 Cloudflare의 오래된 설치 파일 cache가 개입하는 경로가 아니다.
- 파일 대조: NAS가 실제 제공하는 Setup SHA-256은 `a7347a03d1b0e7de50c1dfd84e2885d454ece509582ac2b4e009a7b5a02ae59e`, Agent SHA-256은 `376e48aeef7e8ef06de524fad500a28f440d34daf4cf7695cb8ad532d7b1dae1`이며 최종 로컬 release와 바이트 단위로 일치한다. Setup의 FileVersion/ProductVersion은 `1.10.30.0`이다.
- 결론: 서버 다운로드 산출물과 실행 backend는 최신이다. 다만 이미 반쪽 연결이 된 문제 PC는 서버 파일 교체만으로 설치 프로그램이 자동 실행되거나 유효 token이 새로 생기지 않으므로, 그 PC에서 1.10.30을 새로 내려받아 실행하고 계정을 한 번 재연결해야 한다. 다운로드 폴더에 token별 설치본과 `(1)`, `(2)` 사본이 남을 수 있으므로 실행 화면 또는 파일 속성의 1.10.30을 기준으로 구분한다. 재부팅은 필요하지 않다.

## 2026-09-01 NAS Drive 전 경우 재감사·1.10.31

- 사용자 요청: 서버 다운로드 반영 여부뿐 아니라 설치·업데이트·연결·상태·로그아웃·종료·재시작의 가능한 경우를 다시 검토하고 직접 테스트한다.
- 추가 발견: 1.10.30은 token/config 저장 뒤 foreground 첫 heartbeat를 기다린 다음 background를 시작했다. 이 단일 요청이 순간 실패하면 자동 재시도 프로세스가 생기기 전에 전체 연결 흐름이 중단될 수 있었다. 파일관리의 별도 PC 연동은 서버 등록만으로 성공을 표시했고, 플랫폼 polling 404·410은 pairing token 참조를 남겨 같은 화면의 새 요청을 막을 수 있었다.
- 1.10.31 구현: durable config/DPAPI 검증 직후 background를 먼저 보장하고 foreground heartbeat 실패는 background 재시도로 넘긴다. 플랫폼은 connecting을 online으로 축약하지 않고 만료/소실 pairing 참조를 비운다. 파일관리 연동도 `connectionState=online`과 `lastSeenAt`을 모두 확인해야 성공으로 표시한다. Windows 비관리자 symlink EPERM은 해당 테스트만 명시적으로 skip하며 NAS Linux에서는 실제 symlink 경계 검사를 유지한다.
- Windows 검증: backend test files 13/13, Agent source/package self-test, Setup build/self-test, Node syntax가 통과했다. 완전 종료 뒤 관련 프로세스 0개·runtime marker 0개, 재시작 뒤 background launcher 1개를 확인했다. 실제 화면에서 1.10.31 동일 버전은 `최신 버전`, 설치된 1.10.30 대비 1.10.31은 `업데이트` 버튼과 두 버전을 정확히 표시했고 무프로필 로그인 창이 전면에 열렸다. 현재 PC는 최종 1.10.31과 background 1개 상태다.
- 검증 경계: Windows frontend build는 코드 오류가 아니라 로컬 pnpm/node_modules의 중복 eslint plugin 경로 충돌로 중단됐다. NAS Linux의 clean dependency 환경에서 production build와 전체 테스트를 수행한 뒤 운영 배포·hash·서비스 상태를 확정한다. 실제 문제 PC의 계정 비밀번호와 token은 자동 사용하지 않으므로 새 설치본에서 정상 첫 heartbeat를 한 번 체감 확인해야 한다.

### 1.10.31 NAS 운영 배포 결과

- 서버 상태 시간 경계를 `deviceSyncSecurity.getDeviceConnectionState` 순수 함수로 분리해 revoked, 90초 최초 연결 유예, 30초 이내 online, 만료 offline을 실제 값으로 테스트했다. Windows에서는 비관리자 symlink 생성만 명시적으로 skip했고 나머지 13개 test files가 통과했다.
- commit `cade076`을 GitHub와 NAS live worktree에 반영했다. NAS Linux backend test files 13/13은 문서 변환 통합 2건과 실제 symlink 경계까지 모두 통과했다. frontend production build와 react-pdf/PDF.js API·Worker 4.8.69 gate도 통과했다. 기존 unrelated lint warning과 fileTrash test 시작 시 document-studio 상태 파일 EACCES 경고는 있었지만 test/build exit는 성공했다.
- `msp-backend`를 restart/save했고 online이다. `ssh`, `tailscaled`, `nginx`, `docker`, `pm2-root`, `cloudflared`는 모두 active이며 내부 `127.0.0.1:3030`과 공개 HTTPS는 HTTP 200이다. 공개 설치 endpoint는 잘못된 token에 정상적으로 401을 반환하고 `cf-cache-status: DYNAMIC`이므로 구버전 binary cache 경로가 아니다.
- 최종 NAS·로컬 Agent SHA-256은 `2dc2609ea6a9c89a59d6a97af3eb054d2cd4809566f6ab5a396c09b3233ab17d`, Setup SHA-256은 `e65ce0131119f06ea0f397c6a4ae6567ac4a76be7d243b236af47978496e8a53`로 일치한다. Setup FileVersion/ProductVersion은 `1.10.31.0`이다.
- 남은 실제 장치 경계: 장애가 난 별도 PC의 기존 반쪽 관계는 1.10.31을 새로 내려받아 계정을 한 번 재연결해야 새 token과 첫 heartbeat가 생긴다. 그 PC의 실제 자격 증명을 자동 사용하지 않았으므로 웹과 Drive가 online으로 함께 수렴하는 최종 체감 확인만 남는다. 재부팅은 필요하지 않다.

## 2026-09-01 NAS Drive 1.10.32 설치 직후·웹에서 탐색기 전면 열기

- 사용자 요청: 설치가 끝난 직후 NAS Drive 폴더가 열린 파일 탐색기 창이 바로 눈앞에 보여야 한다. NAS 웹의 PC 연동 화면에서도 이미 설치된 NAS Drive를 직접 여는 방법을 제공한다.
- 원인: 설치 프로그램의 `설치 완료 후 NAS Drive 열기` 체크는 동일 버전·업데이트 등 일부 경로에서 launcher `--open`을 실행해 실제 탐색기 대신 제어 창을 띄웠다. pairing Agent의 Explorer 실행은 설치/진행 창과 전면 순서가 경합했다. 웹 `openLinkedDrive`는 브라우저 localStorage에 해당 계정 deviceId가 없으면 설치된 Drive 열기 대신 새 연동 흐름으로 되돌아갔다.
- 1.10.32 구현: Agent의 개인 Drive 열기는 설치된 native launcher `--open-drive-after-install`로 위임한다. launcher는 설치·pairing이 profile 경로를 기록할 때까지 최대 45초 기다리고, protocol deviceId가 있으면 그 profile의 개인 root를 선택한다. Explorer Shell의 실제 폴더 경로가 같은 창을 찾은 뒤 복원·맨 앞으로 활성화한다. 경로가 준비되지 않으면 무한 대기하지 않고 계정 연결 안내를 표시한다.
- 웹 UX: PC 연동 대화상자에는 현재 브라우저의 연결 표식과 무관하게 `설치된 NAS Drive 열기` 버튼이 보인다. 명시적으로 누르면 `nas-sync://open-drive`를 호출한다. 기존 deviceId가 있으면 해당 ID를 함께 전달하며, deviceId가 없다는 이유로 자동 재연동하지 않는다. 첫 PC 연동 아이콘 클릭 자체는 기존 보안 규칙대로 연동 시작이며 protocol 자동 실행은 하지 않는다.
- Windows 실화면 검증: 실제 사용자 파일·자격 증명을 사용하지 않고 임시 profile과 빈 안전 폴더로 새 launcher를 실행했다. `visual-open-test - 파일 탐색기` 창이 대상 주소로 실제 전면 표시된 것을 화면과 접근성 트리로 확인했다. 테스트 config를 원래 profiles 0 상태로 복원하고 임시 창·폴더·테스트 background를 정리했다.
- 자동 검증: Agent self-test, Setup C# compile/self-test, Windows `deviceSyncSecurity` 회귀 테스트, frontend production build와 PDF.js API/Worker 4.8.69 검증을 통과했다. 기능 commit은 `5a8ec46`이며 GitHub와 NAS live branch에 fast-forward됐다.
- NAS 운영 검증: Linux Agent self-test와 backend tests 22/22가 통과했다. frontend production bundle `main.3323e6e2.js`를 `/var/www/html`에 반영했다. PM2 재시작 직후 0초 probe만 기동 전 HTTP 000이었고 10초 뒤 `msp-backend=online`, 내부·공개 HTTP 200으로 수렴했다. `ssh`, `tailscaled`, `nginx`, `docker`, `pm2-root`, `cloudflared`는 모두 active다.
- 배포 산출물: NAS와 로컬 Agent SHA-256은 `480419249d0cef1a9e749cfc4ddb5fe2019563e23832791c406a5852c5755924`, Setup SHA-256은 `688f338244b27dcac3ea15b73952d89780e8ebdadeea018a4b4e76b0e271aff4`로 일치한다. 서버 배포 버전은 1.10.32다.
- 프로젝트 메모리: `WIN-INSTALL-WEB-OPEN-116`, `WIN-INSTALL-WEB-DRIVE-OPEN`과 Relation/Code/Patch/Request 기록을 `docs/NAS_PROJECT_LOG.xlsx`에 추가했다. formula error 0, 기존 설명용 `??` 문자열 외 신규 모지바케 없음, 전체 14개 시트 렌더와 변경 범위 시각 검사를 통과했다.
- 남은 경계: 운영 브라우저의 현재 세션은 로그인되지 않아 실제 사용자 계정의 PC 연동 대화상자 클릭은 자동화하지 않았다. production bundle과 버튼 회귀 gate, native protocol·탐색기 전면 표시를 각각 검증했다. 사용자는 새 1.10.32를 설치한 뒤 설치 직후 탐색기 전면 표시와 웹의 `설치된 NAS Drive 열기`를 한 번 체감 확인하면 된다.

## 2026-09-04 NAS 재부팅 뒤 Drive 빠른 자동 복구·1.10.33

- 사용자 요청: NAS 전원을 껐다 켠 뒤 설정과 Drive 연결이 바로 적용되어야 하며, 컴퓨터 재부팅이나 수동 로그아웃 없이 자동으로 복구되어야 한다.
- 확인한 직접 원인: Windows Agent가 시작할 때 최초 heartbeat가 실패하면 오류 종류와 무관하게 `authenticated=false`와 `nextAuthRetryAt=현재+5분`을 기록했다. NAS가 꺼져 있거나 OS·네트워크가 부팅 중인 정상적인 timeout·HTTP 503도 인증 거절처럼 처리되어, NAS가 먼저 살아나더라도 첫 자동 복구가 최대 5분 늦어질 수 있었다. 이후 background 연결 실패는 이미 3초 tick 재시도를 사용하므로 초기 경로만 계약이 달랐다.
- 1.10.33 구현: `initialConnectionRetryDelayMs`가 `HTTP 403`, `Agent 인증 실패`, `WEB_PAIRING_REQUIRED`처럼 확정된 인증 오류에만 5분 지연을 반환한다. NAS 오프라인·timeout·503은 지연 0으로 profile job에 들어가 정상 3초 background tick에서 heartbeat, watcher 준비, pull을 다시 시도한다. NAS가 실제로 네트워크에 돌아오면 Windows를 재부팅하지 않아도 자동 수렴한다.
- 검증: Agent self-test에 503은 즉시 재시도, 403은 인증 지연이라는 고장 주입을 추가했다. Agent build, Setup C# build/self-test, backend syntax, device sync 보안 회귀, 전체 backend tests 22/22가 통과했다. 문서 변환 통합 2건은 기존 Windows 환경 조건으로 skip됐으며 실패는 0이다.
- 배포물: 기능 commit은 `67fc02f`다. Agent/Setup 공개 버전은 1.10.33이며 Agent SHA-256은 `76c94c3d1a701d49d271df83df97bf4a667492035e1ff2b14fa87b24561f8855`, Setup SHA-256은 `18231e574b2f84e8dc9fe59509f6876ad07bd50f19108190f2a523044a7609eb`다. Setup FileVersion/ProductVersion은 `1.10.33.0`이다.
- 서버 부팅 원인과 수정: 실제 부팅은 04:31:45였고 enp6s0 carrier는 04:32:02에 올라왔지만 NetworkManager의 `Auto Ethernet` profile에 `permissions=user:limchanyoung:;`가 있어 사용자 GNOME 로그인 전에는 자동 활성화 대상이 아니었다. `network-online.target`은 loopback만으로 04:32:06에 성공했고 Tailscale·Cloudflare는 default route 없이 재시도했다. 사용자가 04:51:32에 로그인하자 profile과 static `192.168.45.30/24`, gateway `192.168.45.1`이 활성화됐다. profile의 permissions를 비워 system connection으로 전환했으며 autoconnect yes, priority 100, static address와 DNS는 그대로 보존했다. 변경 전 파일은 `/home/limchanyoung/runtime-backups/networkmanager-boot-20260904`에 root 전용으로 보존했다.
- 중복 터널 제거: systemd cloudflared는 `/etc/cloudflared/config.yml`의 origin `127.0.0.1:3030`으로 정상 연결됐지만, GNOME Terminal에서 사용자가 실행한 두 번째 cloudflared가 `/home/limchanyoung/.cloudflared/config.yml`의 origin `127.0.0.1:80`으로 같은 tunnel을 잡아 공개 주소가 자기 자신으로 301 반복됐다. 사용자 cloudflared PID만 종료하고 systemd 인스턴스 하나만 남겼으며 공개 HTTPS가 200으로 복구됐다. 사용자 unit·cron 자동 실행은 없었다.
- 운영 배포·검증: GitHub의 `275d53d`까지 NAS live branch를 clean fast-forward했다. NAS Linux Agent self-test와 backend 22/22가 통과했고 PM2 restart/save 후 `msp-backend` online이다. `ssh`, `tailscaled`, `nginx`, `docker`, `pm2-root`, `cloudflared`는 모두 enabled+active, Tailscale ping 1ms, gateway·DNS 정상, 내부 3030과 공개 HTTPS는 200이며 무인증 Agent 다운로드 endpoint는 401이다. NAS Agent/Setup SHA-256은 로컬 release와 일치한다.
- 프로젝트 메모리: workbook에 `WIN-NAS-REBOOT-RECOVERY-119`, `NAS-BOOT-NETWORK-SYSTEM-PROFILE-120`, `WIN-NAS-REBOOT-FAST-RECOVERY`와 Relation/Code/Patch/Request를 기록했다. formula error 0, 관련 6개 시트 렌더와 변경 범위 시각 검사를 통과했다. 다음 자연 재부팅에서 사용자 로그인 전 online 시각을 관찰하는 것 외에 미완료 작업은 없다.

## 2026-09-06 NAS Drive 다중 계정·계정 간 읽기 전용 공유 1.11.0

- 사용자 요청: 한 Windows PC의 NAS Drive에서 3개 이상 계정을 안전하게 연결·전환하고, 한 계정이 가진 파일·폴더를 같은 PC에 연결된 다른 계정으로 공유하되 파일 내용은 미리 복제하지 않고 목록만 표시한 뒤 열 때 내려받게 한다.
- 다중 계정 UX: 제어 센터에 계정 선택, 계정 추가, 선택 계정 Drive 열기, 웹 관리, 계정 간 공유, 선택 계정 로그아웃을 추가했다. 표시 이름이 같은 계정도 로그인 ID를 Drive 폴더명에 포함해 경로 충돌을 막는다. 선택 계정 전환·추가 뒤 background를 재시작해 profile job과 상태를 즉시 다시 읽는다.
- 로그아웃 안전성: 선택한 `accountKey`만 제거됐는지 확인하며 다른 profile이 남으면 전체 Agent를 미연결 상태로 만들지 않는다. 기존 emergency 정리 경로가 남은 다른 계정을 잘못 지울 수 있던 조건을 제거하고 명시적인 대상 키만 처리한다.
- 공유 계약: `다른 NAS 계정에서 공유됨`을 예약된 읽기 전용 가상 루트로 사용한다. 공유 생성 때 source와 recipient Agent 자격을 둘 다 검증하고 같은 비어 있지 않은 Windows `clientDeviceKey`, 서로 다른 owner, 개인 Drive root, 실경로 containment, 비-symlink 조건을 요구한다. 관계 기록에는 token이나 NAS 절대경로를 저장하지 않고 owner ID·상대경로·표시 메타데이터만 둔다.
- 목록·수화: recipient manifest에는 source 파일의 이름·종류·크기·수정시각만 합성한다. placeholder를 recipient 파일로 업로드하거나 삭제하지 않으며 열기 요청 때마다 현재 공유 관계, recipient 권한, source 계정/root와 containment를 다시 검증한 뒤 원본을 제공한다. source 변경·삭제·공유 해제는 composite revision으로 recipient manifest에 반영되며 오래된 로컬 사본은 기존 Drive 휴지통 정책으로 정리된다.
- 관리 기능: native 공유 창에서 source 계정, recipient 계정, source 메타데이터 트리를 단계적으로 선택해 파일·폴더·전체 root를 공유할 수 있고, 보낸 공유와 받은 공유를 조회·해제할 수 있다. 계정 수를 2개로 가정하지 않아 동일 PC에 연결된 여러 계정 사이에서 관계별로 반복해 사용할 수 있다.
- 구현 위치: `backend/accountDriveShares.js`, `backend/nasRoutes.js`, Windows Agent/Setup 1.11.0, `backend/tests/accountDriveShares.test.js`, `backend/tests/deviceSyncSecurity.test.js`에 반영했다. 실제 자격 증명이나 사용자 파일을 쓰지 않는 3계정 native 렌더 QA에서 제어 센터와 공유 창의 배치·선택 흐름을 확인했다.
- 로컬 검증: 새 공유 helper 단위 테스트, Agent self-test, Setup C# compile/self-test, 전체 backend 회귀 테스트를 통과했다. workbook에는 `WIN-ACCOUNT-SHARE-BOUNDARY`, `WIN-MULTI-ACCOUNT-ONDEMAND-SHARE`와 Relation/Code 기록을 추가했고 formula error 0 및 변경 시트 렌더 검사를 통과했다.
- 운영 배포: 기능 commit `c89fc78`을 GitHub와 NAS live branch에 clean fast-forward했다. NAS에서 Agent self-test와 backend 전체 14개 테스트 파일을 통과했으며, Linux에서만 실행되는 문서 변환 통합 2건도 실제 변환에 성공했다. `msp-backend` restart/save 뒤 online이고 `ssh`, `tailscaled`, `nginx`, `docker`, `pm2-root`, `cloudflared`는 모두 active다. 내부 3030과 공개 HTTPS는 200, 미인증 Agent 업데이트와 공유 browse는 각각 403이다.
- 배포 산출물: NAS와 로컬 Agent SHA-256은 `d9b8f934baa4698b47c99a992d28e057b541850ec80b340bc76a219874d0e606`, Setup SHA-256은 `73f4af26992b7c0acaceab1db7f75404d8da622dfa77e9d00d0c7b3f2bbdbd0e`로 일치한다. 서버 배포 버전과 workbook 상태는 1.11.0 운영 배포 완료로 맞췄다.
- 남은 체감 검증: 실제 사용자 계정 token과 파일은 테스트에 사용하지 않았다. 사용자가 1.11.0 Setup을 설치한 뒤 같은 PC에 계정 2개 이상을 연결하고 작은 테스트 파일 하나를 공유해 탐색기 목록 표시·첫 열기 hydration·공유 해제를 체감 확인하면 된다. 실패 시 기존 계정·원본 파일을 훼손하지 않도록 read-only/권한 재검증 계약은 자동 테스트와 서버에서 검증됐다.

## 2026-09-06 다중 계정 공유 2차 논리 경계 검토

- 사용자 요청: 구현이 너무 빨리 끝난 것은 아닌지, 다중 계정·공유 로직에 논리 오류가 없는지 재검토한다.
- 발견 1: recipient 공유 manifest와 composite revision이 `personal-drive`가 아닌 일반 추가 동기화 root에도 합쳐질 수 있었다. 일반 root에서는 Agent의 read-only 공유 경로 보호도 적용되지 않으므로 잘못된 placeholder가 업로드 대상으로 해석될 여지가 있었다. 서버 changes·manifest·file과 mutation 예약 경로를 syncRoot kind에 맞게 분리했다.
- 발견 2: native 공유 CLI의 deviceId 조회가 실패하면 활성 profile 또는 첫 profile로 fallback했다. 오래된 UI snapshot이나 잘못된 인자가 다른 계정의 browse/list/revoke로 이어지지 않도록 요청 deviceId exact-match만 허용하고 없으면 즉시 실패하도록 변경했다.
- 발견 3: 공유 폴더 안의 중간 symlink가 같은 source 계정 root의 공유 범위 밖을 가리킬 때, 기존 다운로드 검증은 계정 root 안이라는 사실만 확인했다. 이제 lexical path와 realpath가 모두 선택한 파일·폴더 자체의 root 안에 남는지 확인한다.
- 검증: exact profile self-test, personal-drive-only route 회귀 gate, 선택 공유 root realpath gate와 helper 단위 검사를 추가했다. Agent/Setup을 다시 빌드하고 패키지 self-test, 로컬 backend 전체 14개 테스트 파일을 통과했다. Windows 비관리자 환경의 symlink 생성 1건과 문서 변환 통합 2건만 환경 조건상 skip이며 해당 검사는 NAS Linux 배포 단계에서 실행한다.
- 프로젝트 메모리: `WIN-MULTI-ACCOUNT-ONDEMAND-SHARE` 상태와 `WIN-ACCOUNT-SHARE-BOUNDARY`에 personal-drive 전용, exact deviceId, 선택 공유 root realpath 규칙을 보강했다. formula error 0과 관련 범위 렌더를 확인했다.
- 배포 버전 보정: 첫 1.11.0과 경계 보완판이 같은 semantic version이면 이미 설치한 PC의 updater가 새 binary를 구분하지 못하므로 공개 버전을 1.11.1로 올렸다. Agent 상수, 서버 metadata, npm package/lock, Setup Assembly/File/ProductVersion을 함께 맞췄다. 1.11.1 Agent SHA-256은 `363c42f92d23c39ea3674b53cbdd07d57da86133b8a716cf82c6cb09e7a164f8`, Setup은 `70120cc2ea21e2785b366040d1e5c4be95a8cf74f49ccada1fb8627f954ddcb1`이다.
- 운영 완료: 경계 보완 `3bc145a`와 1.11.1 release `c6347ce`를 GitHub와 NAS live branch에 clean fast-forward했다. NAS Linux에서 중간 symlink 공유 범위 이탈 검사를 포함한 Agent self-test와 backend 전체 14개 테스트 파일이 통과했고 문서 변환 통합 2건도 성공했다. release 재배포 뒤 핵심 공유·보안 테스트도 다시 통과했다. PM2 restart/save 뒤 `msp-backend` online, 필수 서비스 active, 내부·공개 HTTP 200이며 1.11.1 상수와 위 두 배포 파일 SHA-256이 NAS·로컬에서 일치한다.

## 2026-09-06 NAS 디스크·계정 루트·20GiB 전환 사전 진단

- 사용자 요청: 최근 가입 계정의 실제 저장 루트와 기존 저장 방식의 문제를 확인하고, 실제 사용량이 20GiB를 넘는 계정을 제외한 기존 계정 및 신규 계정 기본 할당량을 20GiB로 낮추는 작업을 검토한다. 관리자 용량 화면에는 전체 NAS 공간, 사용자 할당, 할당량 중 실제 사용, 사용 가능한 공간을 구분해 표시할 예정이다. 이번 단계에서는 가장 먼저 실제 디스크 사용량만 확인하며 용량 값이나 경로는 변경하지 않는다.
- 물리 디스크: NAS 데이터는 `/dev/nvme0n1p1` ext4 한 개가 `/mnt/nas`에 마운트되어 있다. 총 1,967,845,998,592 bytes, 사용 87,256,711,168 bytes, 가용 1,780,552,622,080 bytes로 약 1.8TiB 중 82GiB 사용·1.7TiB 여유다. 별도 `/dev/nvme1n1p2` 약 1.8TiB는 Debian `/` 시스템 디스크이며 NAS 데이터 볼륨과 합쳐져 있지 않다.
- 주요 실제 사용처: `/mnt/nas` 82GiB 중 사용자 계정 root 합계는 약 2.441GiB다. 나머지는 주로 계정 밖의 설치 자료, 과제 자료, backup, 임시 업로드와 Agent incoming 저장소다.
- 계정 할당: 승인 계정 22개, 승인 대기 0개다. 할당량 합계는 1,401GiB지만 실제 계정 사용량은 약 2.441GiB이며 20GiB를 초과해 사용 중인 계정은 0개다. 따라서 현재 조건을 그대로 적용하면 22개 모두 20GiB로 낮출 수 있고 총 할당은 440GiB가 된다. 아직 실제 quota 변경은 하지 않았다.
- 최근 계정 루트: 최근 승인 계정들은 `members.json`의 `personalRootPath=/users/<loginId>`와 실제 `/mnt/nas/users/<loginId>`가 일치하며 폴더도 존재한다. `rootPath`가 빈 값이어도 현재 접근 코드가 같은 소문자 `users/<loginId>`를 fallback으로 사용하므로 최근 계정 자체의 저장 위치는 정상이다.
- 기존 구조 문제: 오래된 계정에는 `/mnt/nas/<loginId>`, `/mnt/nas/USERS/<loginId>`, `/mnt/nas/users/<loginId>`가 혼재한다. 일부 계정은 현재 유효 root와 별개인 과거 폴더가 동시에 남아 있고, 현재 어떤 계정에도 할당되지 않은 `users`/`USERS` 하위 폴더도 확인됐다. 합계가 수백 MiB 수준이라 디스크 부족의 주원인은 아니지만, 자동 이동·삭제 전에 소유권과 데이터 최신성을 별도로 확인해야 한다.
- 판단: 관리 화면에서 작게 보인 값은 물리 디스크 여유가 아니라 1,401GiB의 논리 할당과 5% 시스템 reserve, 비계정 사용량을 차감한 `availableForAllocation`일 가능성이 높다. 다음 구현에서는 물리 사용량과 논리 할당량을 한 막대로 혼합하지 않고 네 가지 수치를 명시적으로 구분해야 한다.

## 2026-09-06 Debian 시스템 디스크 사용량 추가 확인

- 사용자 요청: NAS 데이터 디스크와 별도로 Debian 및 NAS 서버 프로그램이 설치된 시스템 디스크의 현재 사용량을 확인한다.
- 확인 결과: 시스템 디스크는 Seagate FireCuda 520 2TB의 `/dev/nvme1n1p2` ext4이며 `/`에 마운트되어 있다. 총 1,966,309,933,056 bytes, 사용 165,613,916,160 bytes, 가용 1,700,737,417,216 bytes로 `df -h` 기준 1.8TiB 중 155GiB 사용, 1.6TiB 여유, 사용률 9%다. EFI 512MiB와 swap 977MiB 파티션이 별도로 있다.
- 확인된 구성별 사용량: 프로젝트 checkout은 2.5GiB, `/var/www/html`은 77MiB, root PM2 상태는 3.6MiB다. Docker는 image 4.731GB, active container writable layer 835.1MB, volume 66.25MB이며 journal 로그는 2.1GiB다.
- 운영 주의: `/` 전체 `du`는 장시간 디스크 순회를 유발해 수치 확인 후 중단했다. 시스템 디스크는 9% 사용으로 여유가 충분하며 현재 정리 작업은 필요하지 않다. 파일 삭제나 Docker prune은 수행하지 않았다.

## 2026-09-06 시스템 디스크 1TiB 보조 NAS 저장공간 검토

- 사용자 요청: Debian과 NAS 프로그램이 설치된 시스템 디스크의 여유 공간 중 약 1TB를 NAS 저장공간으로 추가하고, 장래에 공간이 부족하면 복잡한 파티션 작업 없이 설정 한 번으로 더 넓게 사용할 수 있는지 검토한다.
- 현재 기반: 시스템 `/dev/nvme1n1p2`는 `/`에 직접 마운트된 단일 ext4 파티션이며 LVM이나 RAID 위에 있지 않다. 확인 시점 가용 공간은 약 1.6TiB다. ext4 project quota 기능과 `prjquota` 마운트도 현재 활성 상태가 아니다. 운영 코드는 `NAS_ROOT=/mnt/nas` 단일 데이터 파일시스템을 기준으로 root 경계, `statfs`, quota, upload, backup, chat 임시 저장소를 계산한다.
- 권장 구조: 시스템 파티션을 축소해 별도 1TB 파티션을 만드는 방식은 채택하지 않는다. 대신 `/srv/nas-overflow` 같은 전용 디렉터리를 보조 NAS 볼륨으로 등록하고 초기 사용 상한을 1TiB로 둔다. 프로젝트 checkout 자체가 아니라 사용자 파일, 문서 변환 결과, AI 산출물처럼 커지는 데이터만 명시적 배치 정책에 따라 이 볼륨을 사용한다.
- 원터치 확장 원칙: 향후 관리 설정은 파티션 크기를 변경하지 않고 보조 볼륨의 논리 상한만 높인다. 확장 전 디스크 상태, 실제 여유 공간, 진행 중인 쓰기, 백업 상태를 검사하고 설정을 원자적으로 저장하며 감사 기록과 되돌리기 값을 남긴다. 시스템 디스크의 남은 공간 전부를 허용하지 않고 Debian, Docker, 로그, 업데이트를 위한 최소 300~400GiB 또는 정책상 더 큰 보호 여유 공간을 항상 남긴다.
- 강제 한도: 애플리케이션 계산만으로는 Docker·로그·관리자 직접 쓰기를 막지 못하므로 최종 구현은 ext4 project quota 같은 파일시스템 강제 한도와 애플리케이션 용량 원장을 함께 쓰는 것이 안전하다. 현재 project quota가 비활성이라 이를 도입하는 일회성 유지보수 단계와 재부팅 검증이 먼저 필요하다.
- 구현 영향: 다중 볼륨 registry, 볼륨별 전체·사용·예약·할당 가능 용량, 계정/파일별 배치 위치, 업로드·공유·검색·휴지통·버전·Agent 동기화·backup의 교차 볼륨 경계, 볼륨 장애 시 읽기/쓰기 상태를 함께 설계해야 한다. 초기에는 기존 `/mnt/nas` 데이터를 이동하지 않고 신규 계정 또는 선택한 큰 폴더만 보조 볼륨에 배치하는 방식이 가장 안전하다.
- 검증 및 상태: 파일시스템과 코드 구조를 읽기 전용으로 확인했으며 파티션, mount, quota, 사용자 데이터, 서비스 설정은 변경하지 않았다. 이 항목은 설계 검토 완료·구현 미착수 상태다. 다음 안전 조치는 보호 여유 공간과 보조 볼륨 배치 대상을 확정한 뒤 유지보수 창에서 project quota 기반을 먼저 준비하는 것이다.

## 2026-09-06 보류 작업 원장 및 계정별 파일 관리자 경로 격리

- 사용자 요청: 앞으로 미룬 문제를 계속 기록할 `보류 작업` 시트를 만들고, A 계정에서 b 폴더를 연 뒤 로그아웃해 K 계정으로 로그인했을 때 A 계정의 b 경로가 파일 관리자에 남았던 계정 경계 문제를 해결한다.
- 원인: 서버는 새 로그인 세션의 `getAccessBasePath`와 `resolveInside`로 파일 접근을 다시 제한해 A 계정 파일을 K 계정에 보내지 않았지만, 브라우저의 `WindowProvider`가 로그인 화면보다 바깥에서 계속 살아 있었다. 현재 파일 관리자 경로도 모든 계정이 공유하는 `nas_file_manager_path` 키였고 열린 창·작업표시줄 순서·포커스·z-index를 로그아웃이나 계정 전환 때 비우지 않아 이전 계정의 경로 문자열이 남았다.
- 수정: `windowWorkspaceIdentity.js`에 `userUid → loginId → id → username` 순서의 계정 식별과 계정별 현재 경로 키를 추가했다. legacy 전역 경로 키는 폐기했다. `WindowContext`는 사용자 변경 이벤트와 500ms 보조 검사를 함께 사용해 로그아웃·계정 교체를 감지하고 열린 창, 작업표시줄 순서, 포커스, z-index, 현재 경로를 목적 계정 상태 또는 루트로 함께 전환한다. 일반 로그아웃과 401 강제 로그아웃은 즉시 변경 이벤트를 발생시킨다.
- 보류 원장: `docs/NAS_PROJECT_LOG.xlsx`에 `보류 작업` 시트를 추가했다. 보류 ID, 등록일, 상태, 기능 ID, 요청·문제, 보류 이유, 현재 확인, 재개 조건, 다음 안전 작업, 관련 기록, 최근 갱신일을 기록하며 상태 선택 목록을 제공한다. 최초 항목은 20GiB quota 전환, 시스템 디스크 1TiB 보조 볼륨, AI 파일 에이전트 3건이다. 재개·완료 시 삭제하거나 새 행을 중복 생성하지 않고 같은 보류 ID의 상태와 근거를 갱신한다. `AGENTS.md`, 메모리 정책, README, Memory_Process, Do_Not_Break, Feature/Relation/Code/Patch/Request/Generated 시트에도 운영 규칙과 이번 변경을 연결했다.
- 검증: 로컬과 NAS Linux에서 legacy 전역 경로 비상속, A→K 계정 전환, A→로그아웃 루트 초기화 회귀 3/3을 통과했다. 양쪽 production build와 PDF.js API/Worker 4.8.69 검사를 통과했다. workbook은 artifact-tool로 import/edit/export했고 신규·변경 시트를 렌더해 표와 줄바꿈을 확인했으며 formula error 0, replacement character와 `????` 0건, xlsx ZIP 무결성, 상태 validation을 확인했다.
- 운영 배포: 기능 commit `b0beba1`을 GitHub와 NAS live branch에 clean fast-forward하고 NAS에서 frontend를 다시 빌드했다. PM2 restart/save 뒤 `msp-backend`는 online이며 `ssh`, `tailscaled`, `nginx`, `docker`, `pm2-root`, `cloudflared`는 모두 active다. 내부 3030과 공개 HTTPS는 200이다.
- 남은 확인: 실제 사용자 자격 증명과 파일은 테스트에 사용하지 않았다. 다음 실제 A→K 전환 때 A의 열린 창과 경로가 사라지고 K의 루트 또는 K 전용 저장 경로만 표시되는지 화면에서 한 번 체감 확인한다. 서버 경계와 자동 회귀·build·운영 배포는 완료됐다.

## 2026-09-06 관리자 서버 설정·자원 모니터링

- 사용자 요청: 관리자 또는 마스터의 시스템 설정에 `서버 설정` 페이지를 추가해 NAS 컴퓨터의 CPU, RAM, 디스크 등 자원 종류와 현재 사용량을 표시한다. 사용자 관리에 있는 NAS 저장공간 원장은 두 페이지에 모두 유지한다. 전력 등은 실제 측정 가능할 때만 표시한다.
- 실장비 확인: Ryzen 5 3400G 4코어/8스레드, 현재 인식 메모리 약 5.7GiB와 스왑 약 977MiB, 시스템 Seagate FireCuda 520 2TB NVMe와 NAS 데이터 Crucial CT2000P3PSSD8 2TB NVMe를 확인했다. `/sys/class/hwmon`에서 CPU `Tctl`, AMD GPU edge, 두 NVMe 온도는 읽을 수 있다. `fan*_input`, `power*_input`, powercap은 없어서 팬·전력은 추정하지 않고 화면에서 숨긴다.
- 구현: `backend/serverMetrics.js`가 `os`, `/proc`, `statfs`, 인수 배열 `lsblk`, hwmon을 읽어 CPU 사용률·1/5/15분 부하, 물리/논리 코어, 메모리·스왑, 시스템/NAS 볼륨, 물리 디스크와 유효 센서 값을 집계한다. 장치 일련번호, 환경 변수, 프로세스 목록, 사용자 파일은 응답하지 않는다. `GET /api/system/metrics`는 `requireManager`를 거치는 MASTER/MANAGER 전용 no-store API이며 기존 `getStorageCapacitySummary`도 같은 응답에 넣는다.
- 화면: 시스템 설정의 네 번째 관리자 전용 탭 `서버 설정`에 CPU·메모리 카드, 시스템/NAS 디스크 사용률, 물리 디스크 모델·종류·크기, 온도 센서, 지원될 때만 팬, NAS 저장공간 할당 원장을 표시한다. 5초 자동 갱신과 수동 새로고침을 제공한다. 기존 사용자 관리의 NAS 저장공간 영역은 `StorageCapacityOverview` 공용 컴포넌트로 바꿔 두 화면이 같은 계산값과 문구를 사용한다.
- 검증: `serverMetrics` 단위 테스트와 NAS 실센서 수집이 통과했다. 실서버 반복 검증에서 `fs.promises.readFile('/proc/cpuinfo')`가 pseudo-file 생성 내용의 첫 chunk만 반환해 물리 4코어를 2코어로 표시하는 경우를 발견했고, 작은 `/proc`·sysfs 입력을 동기 완전 읽기로 고정한 뒤 4코어/8스레드로 반복 일치시켰다. NAS 전체 backend 테스트 15개 파일이 통과했고 문서 변환 통합 2건도 실제 성공했다. frontend production build와 react-pdf/PDF.js API·Worker 4.8.69 gate가 통과했으며 기존 unrelated lint warning만 남았다. 무인증 `/api/system/metrics`는 403으로 차단된다.
- 운영 배포: 기능 commit `6c8d5a5`를 GitHub와 NAS live branch에 clean fast-forward했다. 새 `main.e7023c95.js`를 `/var/www/html`에 원자 반영하고 내부·공개 index bundle 일치를 확인했다. PM2 restart/save 뒤 `msp-backend`는 online, `ssh`, `tailscaled`, `nginx`, `docker`, `pm2-root`, `cloudflared`는 모두 enabled+active, 내부 3030과 공개 HTTPS는 HTTP 200이다.
- 프로젝트 메모리: `ADMIN-SERVER-MONITORING`, `ADMIN-METRICS-001`과 Feature/Relation/Code/API/Network/Patch/Request/Generated 기록을 `docs/NAS_PROJECT_LOG.xlsx`에 추가했다. 기존 20GiB quota 전환 보류 행에는 두 관리자 화면의 용량 원장 공용화 완료만 보강하고 quota 정책 자체는 보류로 유지했다. artifact-tool formula error 0과 변경 범위 렌더를 확인했다.
- 남은 경계: 현재 자동화 브라우저는 로그인 화면이라 실제 관리자 계정으로 탭을 클릭하지 않았다. 사용자 자격 증명을 사용하거나 임의 관리자 계정을 만들지 않았으며, 배포 bundle·실센서 응답·권한 차단·운영 서비스 검증은 완료했다. 로그인된 관리자 화면을 새로고침하면 새 탭이 표시된다.

## 2026-09-06 NAS 노트 스튜디오 사전 조사·독립 설계 메모리

- 사용자 요청: NAS 플랫폼에 Notion과 비슷한 노트 프로그램을 도입하되, 블록 문서뿐 아니라 코드 기반 TXT 편집기와 Jupyter처럼 셀 단위로 실행하는 Python 노트북 등 여러 노트 형식을 계속 추가할 수 있게 한다. 구현 전 오픈소스·다른 메모 제품·UI 요소의 배치와 순서·버튼·우클릭 메뉴·명령·단축키·편의 기능·오류 상황을 세밀하게 조사하고, 프로그램별 독립 Excel 설계 파일을 만들어 구현 중 누락과 오류 해결을 막는다. 향후 연동 PC에서 내려받는 노트 앱도 웹과 동일한 UI로 구축한다.
- 조사 범위: Notion 공식 도움말과 AFFiNE, AppFlowy, TriliumNext, SiYuan, Docmost, Outline, Logseq, Joplin, HedgeDoc의 공식 문서·공식 저장소를 비교했다. 편집 기반은 Tiptap/ProseMirror, BlockNote, Yjs/Hocuspocus, Monaco, CodeMirror 6, Jupyter nbformat/server, Docker 격리, Electron과 Tauri의 공식 자료를 검토했다. 출처 URL과 반영 근거는 전용 문서 `Source_Index`에 고정했다.
- 제품 판단: 완성된 외부 앱을 그대로 설치하거나 iframe으로 끼우지 않는다. 기존 인증, 계정별 NAS root, 파일 선택·공유·버전·쿼터, 플랫폼 창 관리자, AI 에이전트, 향후 NAS Drive와 한 권한·상태 모델로 연결해야 하기 때문이다. React/MUI 공통 셸 위에 Tiptap/ProseMirror 블록 편집, Yjs 동시 편집·오프라인, 기존 Monaco 기반 TXT/코드 노트, Jupyter 호환 `.ipynb`와 격리 커널을 note type adapter로 조합하는 방향을 권장한다.
- 라이선스 경계: Tiptap core/ProseMirror/Yjs/Monaco/CodeMirror 같은 허용적 코어를 우선한다. Tiptap Pro의 댓글·snapshot 등 유료 확장에 종속되지 않고 댓글·권한·버전은 NAS 백엔드가 소유한다. BlockNote core와 XL의 MPL/GPL·상용 경계, AppFlowy/Trilium/Docmost의 AGPL, Outline의 BSL Document Service 제한을 명시했으며 라이선스 검토 없이 해당 코드를 복사하지 않는다.
- 독립 설계 메모리: `docs/programs/NAS_NOTE_STUDIO_SPEC.xlsx`를 생성했다. 32개 시트에 README, 제품 원칙과 결정, 경쟁 제품·오픈소스·공식 출처, 정보 구조와 UI 배치, 사용자 흐름, 13개 노트 유형, 블록·slash 명령·우클릭 메뉴·단축키, 데이터베이스 보기, 코드/TXT, Python 노트북, 협업·오프라인·PC 앱, 데이터 모델, NAS 저장 연계, 보안, API 계약, 상태 머신, 오류 복구, 다른 앱 관계, 성능, 접근성, 테스트, 단계별 로드맵과 미결 결정을 기록했다. 이후 NOTE-STUDIO 구현 변경은 해당 시트와 `Change_Log`를 같은 커밋에서 갱신한다.
- Python 안전 경계: 노트북 셀을 backend나 NAS host에서 직접 실행하지 않는다. non-root 격리 컨테이너, read-only rootfs, capabilities 제거, Docker socket/device 미노출, 사용자 선택 파일만 제한된 mount/copy, 기본 network none, CPU·RAM·PID·시간·디스크·출력·활성 커널 수 제한과 interrupt→restart→kill 복구가 필수다. 현재 인식 RAM이 약 5.7GiB이므로 사용자당 active kernel 1개, 서버 전역 1~2개부터 계측하는 보수적 초안을 기록했다.
- 웹·PC 동일 UI: note adapter와 command registry를 공통 React 패키지로 두고, PC 앱은 파일 dialog, offline storage, deep link, single instance, updater만 native adapter로 분리한다. PWA 오프라인 검증 뒤 기존 NAS Drive와의 결합 비용을 포함해 Tauri/Electron을 결정하며, renderer에 전체 파일시스템이나 Node 권한을 노출하지 않는다.
- 기존 프로젝트 관계: 마스터 `docs/NAS_PROJECT_LOG.xlsx`에는 `NOTE-STUDIO` 기능, `DNB-NOTE-STUDIO-001`, 프로그램별 상세 설계 메모리 규칙과 AUTH-ROLE, FILE-MANAGER, FILE-VERSIONING, STORAGE-CAPACITY-ALLOCATION, DOCUMENT-STUDIO, DOCUMENT-WORKSPACE, AI-AGENT, Windows NAS Drive 관계만 추가했다. 세부 기능의 단일 기준은 전용 XLSX다.
- 검증: 전용 XLSX는 artifact-tool로 생성·재가져오기하고 formula error 0건을 확인했다. 32개 시트를 모두 PNG로 렌더한 뒤 4개 contact sheet로 표의 잘림·줄바꿈·한글 표시를 육안 검사했다. 마스터 workbook도 artifact-tool로 수정·렌더하고 formula error 0건을 확인했다. 이번 단계는 조사·설계 문서만 추가했으며 앱 코드, DB, 서비스, 사용자 파일, 운영 설정은 변경하지 않았다.
- 다음 안전 순서: 사용자가 구현 시작을 지시하면 M0 기술 spike로 React 19에서 Tiptap/IME·Yjs·Monaco lazy-load를 검증하고, M1에서 노트 shell·계정 경계·블록/Markdown/TXT/코드·자동 저장·버전·휴지통·NAS 파일 선택을 먼저 완성한다. 협업은 M1.5, Python/데이터베이스는 보안·부하 gate가 있는 M2, PC 앱은 PWA 결과 뒤 M3로 진행한다.

## 2026-09-06 노트 스튜디오 M1 핵심 기반 구현·로컬 검증

- 사용자 요청: 조사에서 끝내지 않고 기능을 하나씩 구현한 뒤 해당 묶음의 부족한 점과 오류를 검토·검증하고, 완료된 다음에 다음 구현으로 넘어가 전체 노트 스튜디오를 완성한다.
- 이번 구현 경계: 첫 묶음은 계정별 영속 저장과 기본 편집 흐름이다. 플랫폼 런처와 전역 앱 창에 `노트 스튜디오`를 등록하고 블록, Markdown, TXT, 코드 4종 노트를 생성·열기·편집할 수 있게 했다. 블록은 Tiptap/ProseMirror, 나머지는 기존 Monaco를 재사용한다.
- 저장·충돌·복구: 모든 역할의 노트 저장소를 관리자 NAS-root 권한과 분리된 `getQuotaBasePath(user)/.note_studio`에 둔다. JSON은 임시 파일 뒤 rename으로 교체하며 노트당 5MB, 버전 최대 100개다. PATCH는 `expectedRevision`이 현재 revision과 정확히 같을 때만 저장하고 불일치는 409 `NOTE_REVISION_CONFLICT`로 중단한다. UI는 850ms 자동 저장과 Ctrl/Cmd+S, 저장 중 추가 입력의 후속 재저장, 저장 상태·충돌·오류 문구를 제공하고 실패해도 현재 창의 입력을 버리지 않는다.
- 탐색·연계: 현재 계정 안에서 제목·본문 검색, 노트 휴지통·복원·확인 후 영구 삭제, 이전 버전을 새 revision으로 복원한다. 기존 NAS picker로 파일·폴더를 검증된 상대 경로 참조로 첨부하고 기존 파일/폴더 창으로 다시 연다. 5MB 이하 UTF-8 TXT·Markdown·일반 코드 파일 가져오기와 MD/TXT/코드/블록 JSON 내보내기를 제공한다.
- 숨김 저장소 경계: `.note_studio`는 일반 파일 목록과 전체 검색뿐 아니라 Windows Agent 동기화 경로 검증, manifest, watcher에서도 제외했다. 내부 JSON과 버전 파일을 사용자가 일반 파일처럼 수정하거나 PC 양방향 동기화로 중복 처리하지 않는다.
- 자동·운영 검증: `noteStudioService`에서 4종 생성, 계정 root 격리, revision 충돌, 버전 보존·복원, 휴지통, 내용 검색, 첨부 revision, 5MB 제한, 100개 retention을 7개 테스트로 확인했다. 저장공간 경계 4개 회귀와 Node syntax, `git diff --check`, frontend production build가 로컬·NAS에서 통과했다. NAS loopback 인증 smoke는 노트 생성→한글 저장→stale revision 409→버전→NAS root 첨부/제거→휴지통/복원→Markdown import/export→테스트 노트 영구 정리까지 통과했다. 첫 빌드 검토에서 Tiptap이 main bundle을 약 129KB 늘린 점을 발견해 노트 앱을 React lazy chunk로 분리했고 main은 약 704KB에서 590.5KB로 줄고 노트 전용 chunk 127KB로 분리됐다. 전체 frontend의 기존 `App.test.js`는 Windows 로컬 Jest가 설치된 `react-router-dom`을 해석하지 못하는 기존 환경 문제로 실패하지만 clean NAS 의존성과 production resolver/build는 성공했다.
- 메모리 갱신: 마스터 workbook의 NOTE-STUDIO Feature/Code/API/Do_Not_Break/Patch/Request를 갱신했다. 전용 `NAS_NOTE_STUDIO_SPEC.xlsx`에는 `Implementation_Status` 시트를 추가하고 Roadmap·Change_Log를 0.2-m1-core 상태로 갱신했다. 두 workbook 모두 artifact-tool 재가져오기에서 formula error 0이며 새 문자의 replacement/mojibake는 확인되지 않았다.
- 운영 배포와 남은 경계: 기능 commit `787bd18`을 GitHub와 NAS branch에 clean fast-forward하고 NAS `npm ci`, backend 회귀 11개, production/PDF.js gate, 내부·공개 HTTP 200과 필수 서비스 active를 확인했다. live bundle은 초기 `main.7baaf336.js`였고 lazy-load 보완은 다음 commit/bundle로 즉시 교체한다. 자동화 브라우저는 로그인 화면이라 인증 입력을 대신하지 않았으므로 로그인된 실제 화면의 한글 IME·커서·재로딩·첨부·휴지통·두 창 충돌 육안 E2E는 남는다. M1의 계층 트리, slash/context command registry, 오프라인 queue도 다음 세부 묶음이다. M1.5 실시간 협업, M2 데이터베이스·Python, M3 PC 앱, M4 AI는 아직 구현하지 않았으며 Python은 격리·부하 gate 전 활성화 금지다.

## 2026-09-06 노트 스튜디오 M1 계층 트리·블록 명령

- 순차 구현: M1 핵심 저장/API의 운영 smoke가 통과한 뒤에만 다음 묶음을 시작했다. 노트 `parentId`를 트리 순서와 들여쓰기로 표시하고 목록 우클릭에서 하위 노트를 만들거나 최상위로 이동할 수 있게 했다. 서버는 자기 자신뿐 아니라 모든 자손 아래로 이동하는 순환 구조를 추적해 409 `NOTE_TREE_CYCLE`로 차단한다.
- 공통 명령: 블록 편집기에서 `/` 또는 Ctrl/Cmd+K로 같은 명령 목록을 열고 본문, 제목 1/2, 글머리표·번호 목록, 인용, 코드 블록, 구분선을 실행한다. 명령 정의·검색과 트리 평탄화는 `noteStudioCommands.js`의 순수 registry로 분리해 마우스·키보드 UI가 같은 동작을 사용한다.
- 검증·배포: backend 계층/순환 회귀를 포함한 note service 8/8, command 검색·부모 우선 트리·legacy orphan/cycle 가시성 3/3, NAS frontend production/PDF.js build가 통과했다. commit `7e8caaa`를 GitHub와 NAS clean branch에 반영하고 live `main.4dc2a7ae.js`, 내부·공개 HTTP 200, 필수 서비스 6개 active, PM2 online을 확인했다. 로그인된 실화면의 우클릭·한글 IME·slash 위치 검증은 사용자의 브라우저 세션이 필요해 남은 육안 gate다.

## 2026-09-06 노트북 NAS 원격 실행의 동적 자원 제어 요구

- 사용자 요청: 성능이 높지 않은 NAS에서 여러 사용자가 동시에 Python을 실행해도 오류 없이 대기·실행되게 하고, RAM·CPU·디스크·GPU 등 장치를 업그레이드하면 운영체제가 인식한 자원을 서버 설정과 실행 허용량에 자동 반영한다. GPU/CUDA·머신러닝·임베딩 같은 고부하 권한은 관리자에게도 맡기지 않고 MASTER만 계정별로 허용한다.
- 실장비 재확인: 논리 CPU 8개, RAM 6,094,794,752 bytes, 확인 시점 MemAvailable 3,420,602,368 bytes, swap 1,024,454,656 bytes 중 1,023,729,664 bytes 사용, load average 0.04/0.04/0.00, cgroup v2의 cpu/io/memory/pids/cpuset controller, AMD Vega 내장 GPU를 확인했다. 시스템 `/` 가용 1,700,667,736,064 bytes, NAS `/mnt/nas` 가용 1,780,552,544,256 bytes다.
- 설계 결정: Python 실행은 backend 프로세스나 NAS host에서 직접 수행하지 않는다. 공통 admission controller가 현재 MemAvailable·CPU load·swap pressure·디스크 보호 여유·온도·활성 작업·예약량을 검사하고, 허용된 작업만 사용자별 non-root 격리 worker에 배정한다. 나머지는 공정한 계정별 대기열에 넣으며 자원 부족을 실패로 처리하지 않는다. 초기 안전값은 전역 active kernel 1개, 계정당 1개이며 실제 측정 뒤 가벼운 작업만 전역 2개로 확장한다.
- 업그레이드 반영: 서버 설정의 실제 장치·사용량 표시는 기존 5초 metrics 수집으로 갱신하고, 실행 scheduler는 고정 사양값이 아니라 매 admission 시 실제 OS/cgroup 값을 다시 계산한다. 자원 감소·온도·메모리 압박은 즉시 신규 배정을 줄이고 실행 중 작업을 순차 중단한다. 증설 자원은 OS가 인식하면 용량 계산에 반영하되, GPU/CUDA와 새 실행 capability는 자동 허용하지 않고 self-test·benchmark·MASTER 활성화 뒤에만 사용자에게 부여한다. 일반 RAM/CPU 교체는 대부분 재부팅이 필요한 하드웨어이므로 OS가 인식하기 전까지 실시간 반영을 보장하지 않는다.
- 상태: 이번 요청에서는 실제 자원과 기존 cgroup/metrics 기반을 읽기 전용으로 확인하고 실행 서비스는 아직 활성화하지 않았다. Python 원격 실행은 노트 스튜디오 M2에서 격리 worker, 예약형 scheduler, 취소/timeout/OOM 복구, 장치 재감지, MASTER 전용 capability 정책과 회귀·부하 테스트를 함께 구현하기 전까지 계속 차단한다.

## 2026-09-06 Python 실행 페이지의 혼합 블록 요구

- 사용자 확인사항: Python 코드를 작성하는 페이지 안에서도 Notion처럼 설명 텍스트, 제목·목록·콜아웃, 파일 참조, 다른 페이지로 이동하는 하위 페이지 블록과 여러 기능 버튼을 함께 배치하고, 이런 문서 블록이 있어도 Python 코드는 정상적으로 실행되게 한다.
- 제품 판단: 이 기능은 raw `.py` 본문에 UI용 문법을 삽입하지 않는다. 노트북 안에 `일반 페이지`, `Python 실행 페이지`, `일반 코드 파일`을 구분한다. Python 실행 페이지는 문서 블록과 실행 가능한 Python 코드 셀을 섞어 저장하고 실행기는 Python 셀만 명확한 순서로 실행한다. 일반 `.py` 파일은 VS Code·터미널·외부 도구 호환성을 위해 순수 소스 파일로 유지하며, 페이지 링크와 설명 UI는 파일 내용 밖의 page metadata 또는 주변 패널에 둔다.
- 계층 원칙: 모든 페이지 유형은 자식 페이지를 가질 수 있다. 하위 페이지는 부모 본문에 이동 블록으로 보이고 왼쪽 트리에도 동일한 계층으로 나타난다. Python 실행 페이지의 텍스트·버튼·파일 블록은 실행 대상이 아니며, 코드 셀의 실행 순서·공유 kernel state·출력·오류·중지 상태를 별도 모델로 관리한다.
- 호환 원칙: Python 실행 페이지는 Jupyter 호환 import/export를 제공할 수 있게 설계하고, `.py` 내보내기는 코드 셀만 순서대로 합치며 문서 블록을 주석으로 포함할지 제외할지 사용자가 선택하게 한다. 숨겨진 실행 상태, 셀 순서 변경, 하위 페이지 이동이 코드 의미를 바꾸는 문제를 막기 위해 `전체 순서대로 실행`, kernel 재시작, 실행 번호와 stale output 표시가 필요하다.
- 상태: 요구와 설계 경계를 기록했으며 아직 Python 실행 페이지나 원격 kernel을 활성화하지 않았다. M2 구현은 먼저 혼합 block schema와 호환 round-trip을 고정한 뒤 격리 실행 scheduler를 연결해야 한다.

## 2026-09-06 Python 실행 페이지의 서버 통합본·로컬 분리 투영

- 사용자 확인사항: NAS 웹에서는 Python 코드, 설명 글, 페이지 링크와 기타 블록을 하나의 실행 페이지처럼 작성한다. NAS Drive로 연동 PC에 보일 때는 실제 실행 가능한 Python 파일과 텍스트·기타 정보 파일로 분리해 일반 파일 도구에서도 문제없이 사용한다.
- 설계 결정: 서버의 block 문서를 단일 기준 원본으로 두고 로컬에는 `페이지명.py`, `페이지명.md`, 필요한 assets와 숨김 mapping manifest를 가진 작업 폴더를 생성한다. `.py`에는 실행 가능한 코드 셀만 넣고 UI·페이지 이동·rich block metadata는 넣지 않는다. `.md`에는 설명 블록을 순서대로 투영하며 manifest가 stable block ID, 원래 순서, 페이지 링크와 양쪽 파일의 revision/hash를 보존한다.
- round-trip 경계: 로컬 `.py`와 `.md` 수정은 cell/block marker와 마지막 revision이 일치할 때 서버 페이지로 역반영한다. 양쪽이 동시에 바뀌면 자동 덮어쓰지 않고 코드·문서별 충돌 비교와 복사본을 제공한다. rich table, database, button, attachment, output처럼 Markdown이나 Python으로 무손실 표현할 수 없는 블록은 manifest/asset에 보존하고 로컬 파일에서 임의 삭제로 간주하지 않는다.
- 실행 원칙: 로컬에서는 생성된 순수 `.py`만 일반 Python으로 실행할 수 있고, NAS 원격 실행은 서버 통합 페이지에서 Python 셀만 순서대로 실행한다. 생성물이라는 이유로 매 동기화 때 전체 파일을 다시 써서 사용자의 로컬 편집을 지우지 않으며, 원자 교체·hash·revision·base snapshot을 사용한다.

## 2026-09-06 Markdown 투영과 rich block 표현 경계

- 사용자 확인사항: 로컬에 분리되는 Markdown 파일이 NAS 웹에서는 Notion처럼 여러 이미지, 클릭 가능한 링크, 목록·구분점, emoji, 글꼴 등 풍부한 표현을 지원할 수 있는지 확인한다.
- 지원 경계: 표준 Markdown/GFM으로 제목, 문단, 굵게·기울임·취소선, 목록·번호·체크박스, 인용, 구분선, 코드, 표, 여러 이미지, 일반/NAS 페이지 링크와 Unicode emoji를 양방향 보존한다. 글꼴 family·크기·색상, 자유 배치, column, callout 세부 스타일, button/action, database view, 접기 상태, 권한, 실행 output은 표준 Markdown만으로 무손실 표현할 수 없다.
- 설계 결정: NAS 웹의 기준 원본은 type과 attrs를 가진 rich block schema로 유지하고 Markdown은 표준 기능의 편집·교환용 투영본으로 사용한다. 고급 블록은 `.msp-page.json`과 assets에 보존하고 MD에는 사람이 읽을 수 있는 fallback 링크·표·텍스트를 둔다. 허용된 제한적 extension을 도입할 수 있지만 raw HTML/MDX의 임의 script 실행은 금지하고 sanitizer와 scheme/URL 검증을 강제한다. 외부 Markdown 편집기가 이해하지 못한 고급 블록을 삭제한 것으로 오인하지 않는다.

## 2026-09-06 미인지 Notion 기능의 지속 조사와 주석 모델

- 사용자 요청: 사용자가 Notion을 많이 사용하지 않아 직접 열거하지 못한 페이지 형식·편의 기능도 조사해 누락 없이 추가하고, 문서와 코드의 주석 처리까지 구현한다.
- 공식 기능 재대조: Notion 공식 도움말 기준으로 page/subpage, text·heading·table·list·toggle·media·file·code·bookmark·embed·equation·button·breadcrumb·목차·mention·reminder·emoji, synced block, page/block/inline comment와 resolve/reopen, database property/view/relation/rollup/formula/template/sub-item/dependency, 권한·version·trash·export를 제품 backlog의 상위 범주로 유지한다. 외부 제품을 그대로 복제하지 않고 NAS 계정 경계·파일·실행 모델에 필요한 기능을 선별 구현한다.
- 주석 구분: `코드 자체 주석`은 `.py`의 실제 `#` 등 언어 문법으로 round-trip하고, `검토 댓글`은 source를 바꾸지 않는 block/cell ID와 선택 범위 anchor 기반 thread로 저장한다. `페이지 토론`, `블록 댓글`, `선택 텍스트 inline 댓글`, `코드 줄 댓글`을 구분하고 답글, @mention, 알림, 해결·재열기, 편집·삭제, 작성자·시간·권한·감사 기록을 가진다. 본문 편집으로 범위가 이동할 때 block ID와 앞뒤 문맥으로 anchor를 복구하며 불확실하면 임의 위치에 붙이지 않고 `위치 변경됨`으로 표시한다.
- 누락 방지 방식: block type, command, context menu, shortcut, importer/exporter, permission, offline/conflict, accessibility, test case를 registry와 전용 `NAS_NOTE_STUDIO_SPEC.xlsx`의 기능 원장으로 관리한다. 각 구현 묶음 뒤 공식 기능·조사 제품과 gap audit를 다시 수행하되, 모든 기능을 한 번에 활성화하지 않고 저장 호환성과 회귀 검증이 끝난 기능만 순차 공개한다.

## 2026-09-06 노트 스튜디오와 문서 스튜디오의 Office 문서 생성 연계

- 사용자 확인사항: 노트나 Python 실행 페이지에서 글·코드를 입력하다가 우클릭해 기능을 추가할 때, 기존 NAS `문서 스튜디오`의 Office 새 문서 생성을 직접 호출하고 저장된 DOCX/XLSX/PPTX/HWP/HWPX를 현재 위치에 파일 블록으로 연결한 뒤 해당 편집기를 즉시 가장 앞으로 연다.
- 기존 기반: 화면의 `문서 스튜디오`는 내부 app ID `document-workspace`이며 `POST /api/document-workspace/documents`가 계정 root, realpath, quota, 형식 allowlist, 고유 이름, 임시파일+원자 rename을 적용해 실제 빈 Office/HWP 문서를 만든다. `문서 변환`은 내부 `document-studio`로 별도 기능이므로 노트의 새 문서 메뉴에서 혼동하지 않는다. 생성 파일은 기존 `openFileWindowByPath(path, true)` 경로로 OnlyOffice 또는 RHWP 편집 창을 전면 활성화할 수 있다.
- 통합 설계: editor selection/caret 또는 block 우클릭의 `삽입 > 문서 만들기`에서 실제 지원 형식만 보여주고, 기본 저장 위치는 현재 노트북/페이지의 파일 폴더로 한다. 생성 전에 현재 page revision을 저장하고, 서버의 공통 blank document service를 재사용하는 note 전용 transaction이 파일 생성과 document-reference block 삽입을 하나의 idempotency key로 묶는다. block 저장 실패 시 새 파일을 휴지통/rollback하고, 파일은 생성됐지만 편집 창 열기만 실패하면 파일을 보존한 채 `다시 열기`를 제공한다.
- 후속 확장: `빈 문서 만들기`, `기존 NAS 문서 연결`, `선택한 글로 문서 만들기`, `현재 페이지를 문서로 내보내기`를 분리한다. 첫 구현은 검증된 빈 문서 생성·연결·전면 열기부터 하고, 선택 내용 변환은 block→OOXML/HWPX fidelity와 되돌리기 검증 뒤 추가한다. 노트는 Office 파일 복사본을 내부에 숨기지 않고 stable file reference만 보유해 파일 관리자·문서 스튜디오·NAS Drive가 같은 실제 파일을 사용한다.

## 2026-09-06 노트에서 만든 Office 문서의 첫 저장 위치와 영속 연결

- 사용자 확인사항: 노트에서 문서 스튜디오의 Office 문서를 만든 경우 첫 저장 때 NAS 위치를 선택한다. 위치 선택기의 기본값은 기능을 호출한 노트북/현재 페이지의 문서 경로이며, 사용자가 계정 내 다른 NAS 폴더를 선택하면 실제 파일은 선택 위치에 저장하되 원래 노트의 문서 블록 연결은 유지한다.
- 저장 UX: 새 문서는 계정별 복구 가능한 draft로 열고 첫 `Ctrl+S` 또는 저장에서 이름·NAS 위치 선택기를 표시한다. 기본 경로는 호출 context의 notebook/page directory이고 사용자가 바꿀 수 있다. 첫 publish 뒤 일반 `Ctrl+S`는 같은 파일에 저장하며, `다른 이름으로 저장`·`복사본 저장`만 다시 위치를 묻는다. 기존 파일을 열었을 때는 새 위치를 묻지 않는다.
- 연결 안정성: 노트 블록은 변경 가능한 경로 문자열만 저장하지 않고 server가 발급한 stable document ID와 마지막 알려진 path/revision을 함께 가진다. 파일 관리자·문서 스튜디오·NAS Drive를 통한 이동·이름 변경은 registry와 참조를 원자 갱신한다. 다른 위치 저장 뒤에도 블록 클릭은 현재 경로를 해석해 같은 문서를 열며, 권한 상실·외부 이동·삭제로 해석할 수 없으면 다른 파일을 추측해 열지 않고 `연결 끊김`과 다시 연결 기능을 제공한다.
- 안전 경계: draft와 최종 위치 모두 계정 personal root, realpath/symlink, quota·물리 여유, 확장자 allowlist와 이름 충돌 정책을 서버가 재검증한다. 블록 삭제는 기본적으로 링크만 제거하고 실제 문서는 보존하며 `링크와 파일 함께 삭제`는 별도 확인 및 휴지통을 사용한다.

## 2026-09-06 Office 문서 기본 저장 경로 해석 교정

- 사용자 교정: 직전 기록의 `현재 페이지의 문서 경로` 고정 해석은 너무 좁다. 사용자가 노트북 내부 트리의 특정 폴더를 우클릭하거나, 파일 영역에서 현재 보고 있는 경로 또는 다른 노트북 기능을 통해 Office 문서 생성을 시작했다면 그 **명령 발생 경로**가 새 문서의 기본 저장 위치다.
- 교정된 동작: 문서 생성 command는 `notebookId`, `invocationDirectory`, 선택된 page/block ID와 당시 directory revision을 draft context에 저장한다. 작성 후 첫 저장 위치 선택기는 `invocationDirectory`를 기본으로 열고, 사용자가 계정 내 다른 NAS 위치를 선택할 수 있다. 명시적 폴더 없이 page 본문에서 호출했을 때만 해당 page의 backing directory를 fallback으로 사용하고, 그것도 없으면 notebook root를 사용한다.
- 경계 변화: 작성 중 원래 폴더가 이동·삭제되거나 권한이 바뀌면 오래된 문자열 경로에 자동 저장하지 않고 stable directory identity로 현재 위치를 다시 해석한다. 해석 실패 시 notebook root로 몰래 바꾸지 않고 위치 선택을 요구한다. 다른 위치에 저장해도 호출 지점에는 문서 reference block/항목을 유지하며 실제 최종 위치를 표시한다.

## 2026-09-06 본문 내 Office 문서 링크 블록 UX 확정

- 사용자 확인: Notion 본문에서 글을 쓰다가 새 하위 페이지를 만들면 현재 문장 아래에 페이지 링크가 생기는 것처럼, 노트 본문의 현재 caret/block 위치에서 Office 문서를 생성하면 작성·첫 저장이 끝난 뒤 바로 그 위치에 클릭 가능한 문서 reference block이 생성되어야 한다.
- 확정 동작: reference block은 실제 파일을 내장하거나 복제하지 않고 stable document ID, 표시 이름, 형식, 현재 NAS 위치, 최신 저장 상태를 가진다. 클릭하면 DOCX/XLSX/PPTX는 OnlyOffice, HWP/HWPX는 RHWP 편집 창을 전면에 연다. 파일을 다른 NAS 경로에 저장하거나 이후 이동·이름 변경해도 block은 같은 문서를 계속 가리키며, 삭제·권한 상실이면 명확한 연결 끊김 상태와 다시 연결을 제공한다.

## 2026-09-06 최근 노트 설계 요구의 전용 원장 동기화 감사

- 사용자 확인 요청: 최근 대화에서 합의한 노트북·Python·Markdown·주석·문서 스튜디오 연계 요구가 모두 영구 기록되고 있는지 확인한다.
- 감사 결과: 직전 9개 요구는 `AI_MUST_READ_PROJECT_RELAY.md`와 commits `12e28c3`부터 `f27bd79`까지 모두 존재했지만, 프로그램별 상세 기준인 `docs/programs/NAS_NOTE_STUDIO_SPEC.xlsx`에는 아직 반영되지 않은 기록 격차가 있었다. 따라서 당시 상태를 `모두 기록 완료`라고 표현하지 않고 전용 원장을 즉시 동기화했다.
- 전용 원장 반영: Decisions, User_Flows, Note_Types, Block_Catalog, Slash_Commands, Context_Menus, Python_Notebook, Collaboration, Data_Model, Storage_Interop, Security, API_Contracts, Error_Recovery, Cross_App_Relations, Performance, Test_Matrix, Implementation_Status, Change_Log에 노트북 물리 계층, 혼합 Python 페이지, NAS 원격 실행과 동적 자원 gate, PY/MD 로컬 투영, Markdown 표현 경계, 댓글/소스 주석, Office 문서 생성·호출 경로 기반 첫 저장·stable reference를 연결했다.
- 검증: artifact-tool로 수정본을 다시 열어 formula error 0, `??`·replacement character·의심 mojibake 0건을 확인했다. 변경된 18개 시트의 관련 범위를 모두 PNG로 렌더해 기존 형식과 줄바꿈·한글 가독성을 확인했고, 출력본과 repo canonical workbook의 SHA-256이 일치한다. 신규 항목은 `설계 확정·구현 전`으로 표시해 구현 완료와 혼동하지 않는다.

## 2026-09-06 노트 스튜디오 M1-F 노트북 물리 계층 1차 구현

- 사용자 요청: 지금까지 합의한 대규모 노트 스튜디오 변경을 실제로 순차 구현한다. 보안과 논리 오류를 최우선으로 하고, 1차 구현 뒤 아직 부족한 점과 새로 드러난 해결 과제를 구현 완료 항목과 분리해 기록한다.
- 이번 구현 경계: 기존 `.note_studio`의 노트·버전 데이터를 자동 이동하거나 변환하지 않았다. 각 계정의 `getQuotaBasePath(user)` 바로 아래에 보이는 `NOTE MANAGER`를 자동 준비하고, 그 안에 사용자가 만든 노트북과 페이지·하위 페이지를 실제 디렉터리로 생성한다. 내부 내용·revision·버전과 노트북 registry는 계속 `.note_studio`에 두어 일반 파일 동기화가 내부 JSON을 직접 수정하지 않게 했다.
- ID와 경로 원칙: 노트북과 페이지는 UUID가 기준이고 표시 제목과 실제 폴더 이름을 분리했다. `/`, `:`, 제어문자, Windows 예약 이름과 끝의 점·공백을 정리하며 같은 이름은 `이름 (2)`처럼 새 폴더로 만든다. 자동 저장 중 제목을 글자마다 바꾸더라도 실제 경로는 흔들리지 않는다. 노트북 간 parent 결합과 실제 폴더를 옮기지 않은 논리 이동은 409로 차단한다.
- 계정·경로 보안: 관리자/마스터라도 노트 저장은 NAS root가 아닌 해당 계정 personal quota root만 사용한다. `NOTE MANAGER` 또는 그 상위 경로의 symlink와 realpath 경계 이탈을 거부한다. 다른 계정의 registry는 별도 root에 저장되어 서로 조회되지 않는다.
- UI: 왼쪽 목록을 노트북 우선 트리로 바꾸고 노트북별 페이지와 하위 페이지를 표시한다. 새 노트북은 실제 폴더 생성임을 안내하며, 노트북이 없으면 새 페이지나 파일 가져오기를 바로 만들지 않고 먼저 노트북 생성을 요구한다. 기존 노트는 `기존 노트` 그룹에서 계속 열 수 있다. 노트북과 형식 아이콘은 별도 색을 입히지 않은 단색 시스템 아이콘을 사용한다.
- 자동 검증: 로컬 note service 15/15, backend 37 pass·2개 환경 조건부 skip, frontend 기능 34 pass와 production build가 통과했다. NAS Linux에서는 LibreOffice 변환과 symlink 경계를 포함한 backend 전체 39/39가 통과했고 frontend production/PDF.js API+Worker 4.8.69 gate도 통과했다. 전체 frontend 중 `App.test.js` 하나는 기존 로컬 `node_modules`의 `react-router-dom` 테스트 해석 실패로 실행되지 않았지만 production build와 노트 관련 테스트는 통과했다.
- 운영 배포: commit `5160dfb`를 GitHub와 NAS live branch에 clean fast-forward했다. live bundle은 `main.3a1e3abc.js`, 내부 3030과 공개 HTTPS는 200, 무인증 notebook API는 401, PM2 `msp-backend`는 online이며 `ssh`, `tailscaled`, `nginx`, `docker`, `pm2-root`, `cloudflared`는 모두 active다.
- 1차 gap 감사: 운영 자동 검증과 배포는 완료됐고 로그인 실계정 화면 검증은 남았다. 외부에서 노트북 경로가 사라지면 500 대신 `NOTE_PATH_MISSING` 상태·409로 복구 안내하고, 활성 하위 페이지가 있는 부모 삭제는 `NOTE_HAS_CHILDREN`으로 차단한다. 명시적인 page/notebook 이름 변경·이동 transaction, 일반 파일이 들어 있는 페이지의 휴지통·영구 삭제 정책, `.msp-page.json` 기반 PC 투영, 파일 관리자와 stable directory ID 통합, note 쓰기 quota admission, 기존 노트의 선택적 이관, 다중 프로세스 잠금은 다음 M1-F 묶음이다. 현재는 사용자 파일을 암묵 삭제하지 않기 위해 페이지 휴지통/영구 삭제가 실제 폴더를 제거하지 않는다.
- 다음 순서: M1-F 2차 transaction과 quota/file-manager 연계를 먼저 구현한다. M1-G Office reference, M1.5 댓글, M2 Python 실행은 이 저장 경계가 안정화되기 전 활성화하지 않는다.

## 2026-09-06 사용자별 서버 자원 보호 정책 1차 구현

- 사용자 요청: 사용자별 저장공간·CPU·RAM 등 현재값과 과거 기록을 관리자가 확인하고, 관리자 수동 기준 또는 감지된 서버 사양으로 자동 계산한 기준을 넘는 작업을 안전하게 차단한다. 장치 업그레이드 뒤에도 새 사양을 자동 반영해야 한다.
- 측정 경계: 저장공간은 각 계정 personal root의 실제 사용량과 quota를 기록한다. 하나의 Node 프로세스가 처리하는 일반 HTTP 요청의 CPU·RAM을 요청 수로 나눠 사용자별 실제 사용량처럼 표시하지 않는다. CPU·RAM·동시 작업은 userUid/jobId를 가진 Python·AI·문서 변환 같은 서버 관리 작업의 예약량과 향후 격리 worker 실제값만 귀속한다.
- 정책 엔진: `backend/resourceControlService.js`가 논리 CPU, RAM, load, swap, 온도와 NAS 여유 공간으로 자동 soft/hard 안전선을 매 수집 시 다시 계산한다. auto/manual, 정책 적용/측정 전용, 1~365일 보존, 사용자별 CPU·RAM·동시 작업 override를 원자 JSON으로 저장한다. 사용자별 한도와 별개로 모든 계정의 CPU·RAM 예약 합계를 전역 soft/hard 안전선과 동기적으로 비교해 30초 metrics 갱신 전 동시 burst도 막는다. soft는 신규 관리 작업을 대기시키고 hard 또는 사용자 한도는 신규 작업을 차단하며, 이미 처리 중인 웹 저장 요청을 죽이지 않는다.
- 이력과 보안: 30초마다 시스템 기록을 날짜별 JSONL에 쓰고 약 2분마다 사용자 storage/관리 작업 snapshot을 포함한다. 관리자 API는 최대 31일·5000점으로 제한하며 일반 사용자에게 공개하지 않는다. 비밀번호·token·파일 경로·환경 변수·프로세스 목록·디스크 일련번호는 기록이나 응답에 넣지 않는다. 사용자 storage 스캔은 매 5초 UI 갱신마다 반복하지 않고 snapshot cache를 사용한다.
- 첫 실제 적용: 기존 문서 변환 background job을 공통 reserve/release admission에 연결했다. 25% CPU·512MiB 예약을 기준으로 시스템 soft 시 10초 간격으로 대기 후 재평가하고, hard/사용자 한도 시 새 작업을 실패 상태로 명확히 차단한다. 완료·실패·취소 모두 finally에서 예약을 해제한다. 레거시 동기 실행 API도 정책을 통과하지 못하면 429와 상태/이유를 반환한다.
- 관리자 UI: 서버 설정에서 현재 허용·대기·차단 상태와 한국어 이유, auto/manual 임계값, 정책 적용 스위치, 기록 보존일, 사용자별 실제 storage와 관리 작업 예약/제한, 1시간·24시간·7일 기록 표를 제공한다. CPU·RAM 사용자값의 범위를 화면에 명시한다.
- 로컬 검증: 정책 자동 계산, soft/hard, 전역 동시 burst, 여유 RAM 회복 뒤 높은 swap 잔류 오탐 방지, 저장/검증, 사용자 CPU·RAM·동시 작업, monitor-only, 이력 비밀/경로 비노출을 포함해 backend 전체 46개 중 44 pass, 외부 변환 도구 조건부 2 skip이다. frontend production build와 PDF.js API/Worker 4.8.69, `git diff --check`를 통과했다.
- 미완료 안전 gate: 정책/이력과 문서 작업 예약 admission은 구현했지만 Python·AI의 실제 프로세스별 CPU/RAM 강제 계측은 아직 활성화하지 않는다. M2에서 non-root cgroup v2 worker, CPU/RAM/PID/time/disk/output/network 제한, 공정 대기열, 취소·재시작 orphan 정리를 함께 통과해야 한다. 이 항목은 master workbook `보류 작업`과 Note Studio 전용 원장에 구현 완료 항목과 분리해 기록했다.
- 운영 검증: commit `95574a0`을 GitHub와 NAS branch에 clean fast-forward했다. NAS Linux 전체 backend 45/45와 frontend production/PDF.js 4.8.69 gate가 통과했고 live bundle은 `main.6d92bef9.js`다. 내부 3030·공개 HTTPS 200, 무인증 metrics/history 403, 짧은 메모리 내 관리자 smoke token으로 metrics/history 200과 잘못된 mode 400을 확인했으며 token은 출력·저장하지 않았다. `ssh`, `tailscaled`, `nginx`, `docker`, `pm2-root`, `cloudflared`는 active이고 PM2 `msp-backend`는 online/save다.
- 실장비 자동값: 논리 CPU 8개, RAM 6,094,794,752 bytes, 계정 22개를 감지했다. CPU soft/hard 70/90%, load 6/8, 가용 RAM soft/hard 1,523,698,688/914,219,212 bytes, 온도 75/85°C, NAS 최소 여유 98,392,299,929 bytes, 기본 사용자 관리 작업 CPU 25%·RAM 914,219,212 bytes·동시 2개다. 확인 시 CPU 2.3%, 가용 RAM 3,434,315,776 bytes, 최대 온도 51.3°C, NAS 여유 1,780,552,417,280 bytes로 gate는 `available`이었다. swap은 100%였지만 가용 RAM이 충분해 과거 swap 잔류만으로 차단하지 않았다.
- 이력/API: root 전용 `backend/data/resource_usage_history/2026-09-06.jsonl`이 700 directory/600 file 권한으로 30초마다 증가하고 gate `available`을 기록하는 것을 확인했다. 비밀·개인 파일 경로는 기록하지 않는다. 공개 브라우저 실화면은 로그인 화면까지만 확인됐고 인증 정보를 임의 입력하지 않았으므로 로그인된 관리자 설정 패널의 육안 확인은 다음 사용자 세션 E2E로 남긴다.

## 2026-09-06 NAS Drive 프로젝트 고정 경로 이동 보조 1차 구현

- 사용자 요청: 초보자가 전체 코딩 프로젝트를 다른 PC와 주고받을 때 여러 고정 절대경로 때문에 원인을 찾기 어려운 문제를 줄인다. 프로젝트 루트와 그대로 유지되는 하위 구조를 기준으로 새 위치를 자동 감지하고, sibling·ancestor 등 프로젝트 밖 참조도 찾을 수 있게 하되 사용자가 바꾸지 않을 수 있어야 한다. UI와 버튼 배치는 기존 개발도구 사례를 조사해 납득 가능하게 구성한다.
- 조사 기준: VS Code의 `${workspaceFolder}`·multi-root 상대 workspace, JetBrains의 `$PROJECT_DIR$`·사용자 path variable·명시적 local/remote path mapping, Python `pathlib.resolve()`·`relative_to()`를 기준으로 삼았다. 모든 문자열과 모든 파일 형식에서 같은 변수를 쓸 수 없으므로 이번 1차는 실제 파일 존재와 프로젝트 경계를 우선 검증하고, IDE별 portable variable 치환은 별도 후속 단계로 분리했다.
- 구현: Windows Agent 1.11.2에 `project-path-portability.js`를 추가했다. 제어센터의 `프로젝트 경로 확인`에서 연결된 계정의 NAS Drive 내부 프로젝트만 선택할 수 있다. 내부 절대경로는 마지막 경로 조각을 기준으로 프로젝트 안에 실제 동일 대상이 존재할 때만 `안전한 자동 변경`으로 기본 체크한다. 프로젝트 밖 경로는 연결된 NAS Drive 전체의 명시 허용 범위에서 suffix가 가장 길게 일치하는 대상이 정확히 하나일 때만 `직접 확인`으로 제안하며 기본 체크하지 않는다. 없거나 둘 이상이면 `변경 안 함`이다.
- UI: 상단에 선택 프로젝트와 `안전한 자동 변경 / 직접 확인 / 변경 안 함` 수를 보이고, 표에서 파일·줄, 판정, 기존 경로, 이 PC 경로를 함께 표시한다. 하단은 `변경하지 않고 열기`, `나중에`, `선택한 경로 적용하고 열기`로 두었다. 적용 뒤 같은 창에서 `방금 변경 되돌리기`를 제공한다. Windows 200% DPI 렌더에서 창·표·버튼 위치와 한글 표시를 확인했다.
- 안전 경계: PC 전체나 다른 계정 임의 경로를 검색하지 않는다. `.env`, credential/secret/token/key 이름, `.git`, `node_modules`, `.venv`, build/dist, binary, 2MiB 초과 파일, symlink를 스캔하지 않는다. plan은 Agent 상태 폴더에 두며 본문·비밀을 기록하지 않고 경로 후보와 hash만 가진다. 적용은 미리보기 당시 파일 SHA-256이 유지될 때만 뒤 offset부터 원자 교체하며, 프로젝트 밖 상태 폴더에 원본을 백업한다. 적용 후 파일 hash가 달라졌다면 undo도 새 편집을 덮어쓰지 않고 중단한다.
- 검증: 내부 suffix 자동 제안, URL 제외, 외부 유일 수동 제안, 외부 중복 미해결, secret 제외, preview 후 파일 변경 차단, 적용·byte 복구를 unit test로 확인했다. Agent self-test, Setup compile/self-test, 네이티브 UI PNG 렌더가 통과했다. 전용 Note Studio 원장과 master workbook의 Feature_Index·Do_Not_Break·Relation_Map·Patch_Log·Request_Archive를 동기화하고 formula error 0과 변경 범위 렌더를 확인했다.
- 운영 배포: commit `dc14017`을 GitHub와 NAS live branch에 clean fast-forward했다. NAS Linux 전체 backend 47/47이 통과했고 PM2 `msp-backend` online/save, 필수 서비스 6개 active, 내부·공개 HTTP 200, update API 무인증 403을 확인했다. 공개 Agent SHA-256은 `40fc9ba9627796ea49435f13cd518e88f2274eb01c39ce28722aa3a33df97aea`, Setup은 `0d90c3843e8a3712f2d44a3064d5ee1a9dc9347c1f0601a852b90c20697043b5`이며 로컬·NAS가 일치한다.
- 남은 단계: 새 Windows 설치본 실화면에서 폴더 선택·적용·undo를 확인한다. `.msp-project.json`/`.msp-page.json`과 전체 hydration 완료 신호가 생기기 전에는 단일 파일 더블클릭 시 자동 팝업을 띄우지 않는다. 이후 완전 투영 프로젝트에만 비차단 알림을 추가하고, VS Code `.code-workspace`와 JetBrains 설정은 각 형식이 공식 지원하는 portable variable로 변환하는 전용 adapter를 추가한다.

## 2026-09-06 NAS Drive 프로젝트 고정 경로 이동 보조 2차 안전성·단축키

- 사용자 요청: 1차 구현 뒤 남은 2차 기능, 부족한 점과 단축키를 추가하고 예상 오류 상황까지 자세히 검증한다.
- 1차 재감사에서 찾은 위험: 여러 파일을 차례로 처리하면 뒤 파일의 preview 충돌이 앞 파일 적용 뒤에 발견될 수 있었고, undo도 같은 이유로 일부만 복원될 여지가 있었다. 저장된 plan의 target을 변조했을 때 현재 NAS Drive realpath 재검증이 없었으며, Windows CFAPI 온라인 전용 placeholder를 일반 파일처럼 읽으면 원하지 않는 다운로드가 시작될 수 있었다. UTF-8 BOM 보존, 수동 대상 선택, IDE 전용 portable 경로와 키보드 작업도 없었다. URL의 `https:` 일부를 Windows drive 경로로 오인하는 경계 사례도 2차 테스트 중 발견했다.
- transaction 보강: 적용과 undo는 선택된 모든 파일의 현재 SHA-256, 예상 offset/문자열, target 존재·종류·symlink·realpath·현재 연결된 계정의 NAS Drive 경계를 먼저 전부 검증한다. 사전검증이 하나라도 실패하면 0개를 변경하며, 실제 저장 도중 실패하면 이미 쓴 파일을 역순 rollback한다. managed plan과 backup symlink도 거부한다. strict UTF-8만 변경하고 BOM과 기존 줄바꿈을 유지한다.
- CFAPI·노출 경계: Windows 분석 전에 `Offline`, `RecallOnOpen`, `RecallOnDataAccess` 파일 속성을 내용 읽기 없이 확인해 해당 파일·하위 항목을 제외한다. 이 메타데이터 확인 자체가 실패하면 분석을 fail-closed한다. 공개 `NAS_PATH_CHANGES.md`에는 파일:줄과 적용 adapter만 기록하고 전체 이전/이후 절대경로와 원본 backup은 Windows 사용자별 Agent 상태에만 둔다.
- 경로 adapter와 UI: VS Code `.vscode/launch.json`, 지원되는 `.vscode/tasks.json` 필드에는 `${workspaceFolder}`, `.code-workspace`의 path에는 workspace 상대경로, JetBrains `.run`/`.idea/runConfigurations`의 허용된 option에는 `$PROJECT_DIR$`를 사용한다. 일반 소스 문자열은 임의 의미 변환을 하지 않고 확인된 이 PC 실제 경로를 사용한다. 사용자는 미해결/외부 항목 하나를 골라 연결된 NAS Drive 안의 파일 또는 폴더를 직접 지정할 수 있고, F5로 현재 placeholder 상태에서 다시 분석할 수 있다. 상태 줄은 안전/확인/미해결과 online-only·인코딩·민감 파일 제외 수를 함께 표시한다.
- 단축키: `Ctrl+Enter` 적용, `Ctrl+Z` 방금 transaction 전체 undo, `Ctrl+A` 변경 가능 항목 전체 선택, `Ctrl+Shift+A` 선택 해제, `Space` 선택 행 체크 전환, `F5` 재분석, `F1` 도움말, `Esc` 닫기를 추가했다. 미해결 항목은 마우스와 키보드 모두 체크를 막고, 확인 필요 항목이 포함되면 적용 직전 다시 확인한다.
- 로컬 검증: URL/공백/JSON escape, 내부·외부·모호·수동 target, VS Code/JetBrains adapter, UTF-8 BOM·UTF-16 제외, placeholder 제외, target 변조, 두 파일 중 뒤 preview 충돌, apply 뒤 파일 충돌의 전체 undo 중단, 공개 report 절대경로 비노출을 신규 단위 회귀로 확인했다. backend 18개 test file 전체가 통과했고 환경 제약 때문에 Windows symlink 2건과 외부 문서 변환기 2건만 조건부 skip됐다. Agent self-test, Setup compile/self-test, 200% DPI 경로 검토 창 렌더를 통과하고 실제 PNG에서 표·상태·5개 보조 버튼·하단 동작 버튼을 확인했다.
- 메모리 동기화: master workbook의 Feature/Do_Not_Break/Relation/Patch/Request/보류 작업과 Note Studio 전용 원장의 Storage/Security/Keyboard/Test/Implementation/Source/Change를 artifact-tool로 갱신했다. 두 파일 모두 formula error 0이며 신규 한글의 replacement/mojibake는 없고 변경 범위를 렌더했다.
- 운영 배포와 남은 항목: commits `d3fbeff`, `d191dc6`을 GitHub와 NAS live branch에 clean fast-forward했다. NAS Linux 전체 47/47, PM2 `msp-backend` online/save, 필수 서비스 6개 active, 내부·공개 HTTP 200, update 무인증 403을 확인했다. 공개 Agent SHA-256은 `5b0c70640d2817dfee4aea8638b2af4636bab55047a921ff3b3c456f8472c101`, Setup은 `b001552ad70a7790ad1b1fb97a3d86ba0aeb35b2e7e9c13e4cc51872e3cd2974`이며 로컬·NAS가 일치한다. 새 Windows 실제 CFAPI placeholder, 파일/폴더 선택 dialog와 모든 키 조합의 사람 손 상호작용은 별도 실PC E2E가 필요하다. `.msp-project` 완전 투영 marker가 없으므로 자동 popup은 계속 금지하고, 현재는 사용자가 제어센터에서 열고 F5로 재분석하는 방식만 제공한다.

## 2026-09-06 노트 슬래시 드롭다운·입력 단축키 전수 조사

- 사용자 요청과 범위: `/` 입력 시 별도 창이 아니라 Notion처럼 caret 가까이에 드롭다운을 띄우고, `Tab`, 목록 자동 연속, `---`, `===`를 포함해 사용자가 아직 알지 못하는 편집 단축키와 입력 편의 기능을 먼저 모두 조사한다. 이번 단계에서는 바로 구현하지 않는다.
- 현재 구현 감사: `NoteStudio.js`는 `/` keydown을 가로채 MUI `Dialog`를 열고 별도 검색 필드로 포커스를 이동한다. 입력한 `/query`가 편집기 안에서 자연스럽게 이어지지 않고 caret anchor·viewport flip·IME composition·async stale result·ARIA 상태 계약이 없다. `noteStudioCommands.js` registry는 문단, H1/H2, 불릿·번호 목록, 인용, 코드, 구분선 8개만 제공한다. `StarterKit` 기본 input rule 때문에 `---`가 즉시 구분선으로 바뀐다.
- 공식 동작 조사: Notion은 `/` 뒤 입력으로 block menu를 필터링하고 화살표·Enter로 선택하며 Esc로 닫는다. 목록·제목 같은 낮은 모호성 marker는 Space를 확정 키로 쓰고 `---`는 즉시 divider로 바꾼다. Tiptap은 Suggestion utility로 trigger, query, client rect, async cancel, render lifecycle을 제공하며 공식 slash 예제 자체는 experimental이다. BlockNote는 title/subtext/badge/aliases/group를 가진 suggestion item 구성을 제공한다. WAI-ARIA combobox/listbox 패턴은 editor DOM focus를 유지하고 `aria-activedescendant`, 방향키, Home/End, Enter, Esc 상태를 노출하는 기준이 된다.
- 프로젝트 권장 UX: `/query`는 본문에 남겨둔 채 caret 아래 비모달 목록으로 표시한다. 최근 사용·기본·제목·목록·미디어/파일·페이지/문서·고급 그룹을 같은 Command Registry에서 만들고, 권한·노트 유형·offline 상태로 숨기거나 이유가 있는 disabled로 표시한다. Up/Down·Home/End 이동, Enter/Tab 실행, Esc 취소, Backspace trigger 경계 닫기, 포인터 hover/click, click-outside를 지원한다. 메뉴가 editor focus를 빼앗지 않아야 하며 IME 조합 중 명령 실행, URL·파일 경로 중간 slash 오탐, 이전 비동기 검색 응답의 역전 표시를 차단한다.
- 입력 규칙 결정안: `#`, `##`, `###`, `-`, `*`, `+`, `1.`, `[]`, `>`, `\"`은 빈 block 시작에서 marker 뒤 Space로 변환한다. `---`, `___`, `***`는 즉시 바꾸지 않고 marker만 있는 빈 block에서 `Tab`을 눌렀을 때 구분선으로 확정하며 ghost hint를 보여주는 방식을 권장한다. 변환 직후 Backspace 또는 Ctrl+Z로 marker 원문을 복구하고 backslash escape를 제공한다. 이 방식은 사용자의 `--- + Tab` 제안을 반영하지만 아직 구현 전이다.
- `===` 경계: CommonMark에서 빈 줄의 `===`는 구분선이 아니라 일반 텍스트이고, 앞줄 텍스트 아래의 `===`는 Setext H1이다. 따라서 `=== + Tab`을 기본 구분선으로 바꾸지 않는다. 강한 구분선이라는 별도 block style을 정식 도입할 경우에만 명시 설정, schema type, Markdown/HTML fallback과 round-trip을 함께 설계한다.
- 상태별 키 우선순위: slash menu가 열리면 Tab은 후보 확정, 목록에서는 중첩, 표에서는 다음 셀, 코드 편집에서는 들여쓰기, Python edit/command mode에서는 Jupyter 호환 동작, dialog/form에서는 일반 focus 이동을 우선한다. 빈 목록 항목의 Enter는 중첩이면 먼저 outdent하고 최상위이면 목록을 종료한다. 전역·rich text·Monaco·Python adapter가 같은 keydown을 이중 처리하지 않게 가장 안쪽 활성 문맥 하나만 명령을 소유한다.
- 추가 조사 목록: Ctrl+B/I/U, Ctrl+Shift+S, Ctrl+E/K/M, Enter/Shift+Enter, 목록 종료·중첩, `@`·`[[`·`+` mention/link, 표 Tab, Shift+F10 context menu, F1 문맥별 도움말을 원장에 추가했다. 슬래시 위치·IME·비동기 취소·접근성·포인터 깜빡임·input rule round-trip·Tab 상태 우선순위·브라우저/OS/Monaco/Python 충돌을 독립 E2E 항목으로 만들었다.
- 기록과 다음 gate: master `NAS_PROJECT_LOG.xlsx`의 Patch/Request와 전용 `NAS_NOTE_STUDIO_SPEC.xlsx`의 Decisions/Keyboard/Slash/Test/Implementation/Source/Change에 모두 `조사·설계 완료 / 구현 전`으로 기록했다. 다음 단계는 Dialog를 제거하고 프로젝트 소유 Tiptap Suggestion extension을 작게 구현한 뒤, 로그인된 실제 브라우저에서 한글 IME·DPI/zoom·키보드·포인터·스크린리더 E2E를 통과시키는 것이다.

## 2026-09-06 실행형 NAS AI 에이전트 1차 구현

- 사용자 요청: 기존 AI처럼 계획만 안내하거나 실제 대화를 기억한다고 꾸미지 않고, ChatGPT 에이전트처럼 현재 로그인 사용자가 NAS에서 할 수 있는 파일·친구·채팅 작업을 실제 수행한다. 관리자/마스터도 자신의 서버 권한 범위에서 사용할 수 있어야 하며, 향후 Python과 다른 언어 프로젝트의 오류 진단·실행으로 확장한다. OpenAI API 비용이 발생하므로 자동 테스트에서 실 API를 소비하지 않는다.
- 확정 원인: 기존 `backend/aiAgentRoutes.js`는 최근 20개 메시지를 평문 prompt로 합치고 OpenAI 응답 텍스트만 받았다. tool schema와 function-call 실행 반복이 전혀 없었고 system prompt가 파일 변경을 직접 수행하지 말라고 명시했다. 따라서 모델이 NAS API를 호출할 방법이 없었고, 긴 대화의 정확한 문장도 검색할 수 없어 기억을 추측했다.
- 1차 실행 도구: Responses API strict function tools로 폴더 목록, 파일명 검색, 텍스트/코드 읽기, 최대 5000개 계정별 AI 대화 키워드 검색, 폴더 생성, 텍스트 새 작성/추가, 파일·폴더 복사/이동/휴지통, 수정일 기준 날짜·월 폴더 정리, 친구 요청, 차단/해제, 채팅 메시지, NAS 파일·폴더 채팅 첨부까지 15개 도구를 제공한다. OpenAI가 직접 filesystem이나 DB를 만지지 않고 현재 브라우저의 로그인 cookie로 고정된 내부 NAS API만 호출하므로 기존 친구 관계·채팅 참가자·quota·휴지통·계정 root 검사가 매 실행마다 다시 적용된다.
- 승인과 감사: 계정별 `ask_each`, `auto_safe`, `auto_reversible`, `auto_all` 네 모드를 제공한다. safe는 폴더/텍스트, reversible은 복사·이동·30일 휴지통, external은 친구·차단·채팅/전송이다. 모든 변경은 call ID idempotency key와 pending/executing/completed/failed/rejected 상태, 실제 결과와 오류를 계정별 action 원장에 남긴다. 덮어쓰기는 `.ai_backups`에 기존 파일을 보존한다. UI는 모델이 만든 가짜 진행 단계가 아니라 반환된 실제 tool event와 승인 대기 작업의 승인·거절을 표시한다.
- 절대 자동화 금지: `auto_all`이어도 영구 삭제, 계정 삭제, 역할·용량·보안 설정 변경, credential/비밀 조회, 임의 shell·코드 실행은 자동화하지 않는다. 관리 기능은 도메인별 전용 tool과 서버 API 권한 검사를 추가한 뒤만 연다. 대상 사용자는 표시 이름/로그인 ID가 정확히 한 명일 때만 확정하며 중복 이름이면 로그인 ID를 다시 요구한다.
- 비용 경계: 기본 모델 `gpt-4.1-mini`를 유지하고 최근 대화 8개를 항목당 1200자로 제한하며 정확한 오래된 대화는 검색 tool로 가져온다. `store:false`, 병렬 tool call 비활성, 요청당 output 900 token, 최대 8 tool call·6 turn, 계정별 기본 일일 50,000 token 상한과 실제 input/output/total usage 원장을 추가했다. 단위 테스트는 mock fetch로 Responses function call 왕복을 검사해 실제 OpenAI API 호출은 0회였다.
- 검증·운영 배포: 신규 AI 단위 4/4, 로컬 전체 backend 49 pass와 외부 변환 조건부 2 skip, Node syntax, `git diff --check`, frontend production/PDF.js를 통과했다. commit `0ed118f`를 GitHub와 NAS 활성 브랜치에 fast-forward하고 NAS Linux 전체 51/51, live `main.86495f4a.js`, PM2 online/save, 필수 서비스 6개 active, 내부·공개 HTTP 200, AI configured=true, 무인증 history 401을 확인했다. OpenAI 과금 요청은 실행하지 않았다.
- 다음 단계와 보류: 로그인된 실제 계정에서 파일 검색→승인/거절→실행, 대화 검색, 4개 auto 모드, 친구·채팅·첨부 전송 UI E2E가 남았다. 그 뒤 날짜별 대량 정리의 더 상세한 preview, Note Studio·Document Workspace, 관리자 설정 tool을 작은 도메인별로 추가한다. Python/다언어는 `PENDING-MANAGED-WORKER-CGROUP-2026-09-06`의 non-root cgroup v2, network none, time/PID/RAM/CPU/disk/output 제한과 자원 admission이 완성되기 전 실행 tool로 노출하지 않는다.

## 2026-09-06 오늘 작업 최종 실제 제품 교차 검증 및 AI 안전 보강

- 사용자 요청: 오늘 요청한 모든 영역을 자체 개념으로만 완료 판정하지 말고 Notion, JupyterLab, OpenAI agent, Nextcloud/OneDrive 같은 실제 프로그램의 공식 동작과 비교하되 NAS 계정 경계·저사양 서버·Files On-Demand 구조에 맞게 변형해 검증한다. 구현되지 않았거나 수정·추가가 필요한 항목을 이해하기 쉽게 최종 정리한다.
- 상세 감사 문서: `docs/AUDITS/2026-09-06_FINAL_VALIDATION.md`에 NAS Drive, 계정 경계, 저장공간/20GiB, 시스템 디스크 확장, 서버 자원, Note Studio, Python 혼합 페이지, 경로 이동 보조, 문서 연동, 실행형 AI를 완료/부분 완료/설계만/실장비 확인 필요로 구분했다.
- 실제 제품 비교 결론: Note Studio의 물리 트리 기반은 맞지만 slash는 아직 중앙 Dialog라 Notion형 caret dropdown이 아니다. Python은 Jupyter식 command registry와 별도 kernel 수명주기가 설계뿐이다. AI는 실제 도구 실행까지 왔지만 OpenAI HITL의 exact-call RunState 재개·도구 guardrail·crash recovery까지는 미완성이다. NAS Drive는 Nextcloud/OneDrive식 다중 계정·상태 모델을 구현했지만 새 PC·재설치·업데이트·NAS reboot·Explorer overlay를 묶은 장시간 Windows E2E와 공인 코드 서명이 남았다.
- 이번 점검 중 즉시 수정: AI가 `.env`, `.git`, `.ssh`, key/certificate, 내부 휴지통·백업을 직접 지정해 읽거나 변경하지 못하게 했다. malformed function arguments는 실행 없이 fail-closed한다. 수정일 정리는 승인 시 최대 500개 source/destination/size/mtime snapshot을 저장하고 실행 직전 전부 동일한지 검사해 TOCTOU를 차단한다. OpenAI와 내부 API timeout을 추가하고 자동 재전송하지 않는다. action JSON은 0600 임시 파일+rename으로 원자 저장한다. 별도 과금되지만 usage 원장에 빠지던 meeting summary 요청을 제거했으며 승인 카드에 실제 대상/경로/메시지/preview를 표시한다.
- 로컬 검증: backend 54 tests 중 52 pass, LibreOffice 조건부 document integration 2 skip, 0 fail이다. 신규 AI 보안 회귀는 민감 경로 차단, 깨진 JSON 미실행, 승인 뒤 변경된 파일 정리 거부를 포함해 통과했다. 모든 OpenAI 시험은 mock fetch라 실제 과금 호출은 0회다. 로그인된 운영 Chrome에서 AI 패널과 저장된 과거 대화·대화/파일/읽기/작업 UI를 직접 확인했다.
- 미완료 핵심: AI durable approval/resume, prompt-injection과 최신 사용자 의도 결속, immutable recipient UID, executing crash recovery, 정확한 token reservation, streaming/semantic search/citation, 관리자·노트·문서 도구가 남았다. Note Studio caret slash/Tab/input rule/IME/댓글/Office 참조/협업과 Python worker가 남았다. quota 기본값은 여전히 50GiB이며 20GiB migration은 보류다. 시스템 디스크 1TiB는 설계뿐이다. 새 Windows 다중 PC E2E와 공인 서명도 보류다.
- 다음 안전 순서: AI durable approval·guardrail·recovery → Note Studio caret command/IME/Tab → 20GiB quota migration → Office stable reference → cgroup worker 기반 Python 정적 진단/격리 실행 → 전용 시험 계정으로 Windows 신규 PC 장시간 E2E 순서다.
- 운영 최종 확인: commit `4e4b306`을 GitHub와 NAS 활성 브랜치에 clean fast-forward했다. NAS Linux 54/54가 모두 통과해 LibreOffice 변환 2건도 성공했다. production build/PDF.js 4.8.69 gate 뒤 live `main.b651dca7.js`를 배포했고 PM2 online/save, 필수 서비스 6개 active, 내부·공개 200, 무인증 AI history 401을 확인했다. 로그인된 Chrome을 새 bundle로 reload해 AI의 5개 탭, 4개 승인 모드, 일일 token 설정과 오늘 사용량을 실제 화면에서 확인했다. 실제 OpenAI 호출과 사용자 파일 변경은 0회다. 업그레이드 전의 ‘직접 작업 불가/무료’ 같은 잘못된 AI 답변은 감사 기록 보존상 그대로 보이므로 다음 UI에서 배포 시각 이전 메시지에 `이전 AI 응답` 구분선을 표시해야 한다.

## 2026-09-06 AI durable 승인 재개·중단 복구 2차 구현

- 사용자 요청: `GOGO LETS DOING`으로 최종 감사에서 정한 다음 우선순위 작업을 즉시 이어서 구현한다.
- 이전 문제: 변경 도구가 `pending_approval`을 반환해도 Responses loop가 이를 일반 성공 `function_call_output`으로 모델에 넘겨 요청을 끝냈다. 사용자가 나중에 승인·거절해도 action만 처리되고 원래 모델 요청은 이어지지 않았다. 실행 도중 서버가 중단되면 action/run 상태가 계속 실행 중으로 남을 수 있었고, 친구·차단·채팅·파일 전송 대상은 승인 시점이 아니라 실행 시 문자열로 다시 검색했다.
- 구현: `call_id`, Responses 입력 문맥, 다음 turn, tool 호출 수를 계정별 `runs.json`에 최대 768KiB·최근 40개로 제한해 0600 원자 저장한다. 승인 대상이 하나라도 있으면 모델 호출을 멈추며, 모든 승인·거절 결과가 모인 뒤 같은 `call_id`의 `function_call_output`으로 원 요청을 이어간다. 승인 후 후속 모델 응답만 실패하면 실제 action은 다시 실행하지 않고 `response_pending`으로 두며 UI의 `작업 재실행 없이 답변만 이어받기`로 복구한다. 복구 재개에서 새 side effect가 생성되면 기존 자동 승인 설정과 관계없이 다시 승인 대기로 둔다.
- 중단·대상 안전성: 5분 넘게 `executing`인 action은 결과를 추측하거나 자동 재실행하지 않고 `recovery_required`로 표시한다. 5분 넘게 `resuming`인 run은 `response_pending`으로 바꾼다. 외부 사용자 작업은 모델 요청 직후 정확히 한 계정을 찾아 UID·loginId·표시명을 action에 고정하고, 승인 실행 직전에 같은 loginId가 같은 UID인지 다시 확인한다. 달라졌으면 `AI_TARGET_IDENTITY_CHANGED`로 중단한다.
- 로컬 검증: mock OpenAI pause/resume 2건과 immutable recipient 1건을 추가했고 전체 backend 57개 중 55 pass, 외부 변환 환경 의존 2 skip, 0 fail이다. Node syntax와 frontend production build(`main.3616ee17.js`)가 통과했다. 첫 NAS 검증에서는 신규 recipient 테스트가 root 소유 운영 `backend/data/ai`에 임시 계정을 만들려 해 EACCES로 실패했다. 제품 동작 실패가 아니라 테스트 격리 결함으로 확인해 `AI_AGENT_DATA_ROOT` 테스트 전용 경계를 추가하고 OS 임시 폴더 subprocess로 옮겼다. 실제 OpenAI API와 사용자 파일·친구·채팅 작업은 호출하지 않았다. `docs/NAS_PROJECT_LOG.xlsx`는 artifact-tool로 관련 10개 시트를 갱신하고 formula error 0, 한글/문자 깨짐 0, 변경 범위 렌더와 출력 hash 일치를 확인했다.
- 운영 반영 경계: commits `74acbab`, `3068d0a`를 GitHub에 push하고 NAS checkout에도 clean fast-forward했다. NAS Linux 전체 57/57이 통과해 문서 변환 통합 2건도 실제 성공했다. 첫 실행에서 운영 data 소유권을 침범한 테스트 격리 문제도 수정 후 NAS에서 통과했다. 그러나 frontend build 도중 NAS가 Tailscale 목록에는 active로 남은 채 ping·SSH에 응답하지 않았고 공개 origin도 HTTP 530이 됐다. 따라서 `/var/www/html` live bundle 반영, PM2 재시작, 서비스·HTTP·로그인 UI 최종 검증은 수행하지 않았으며 완료로 표시하지 않는다.
- 남은 작업: NAS 전원·네트워크가 복귀하면 같은 clean checkout의 build 상태를 먼저 확인하고 live 정적 배포·PM2·서비스·HTTP·로그인 화면을 마친다. 그 다음 deterministic prompt-injection/최신 사용자 의도 guardrail, 정확한 token reservation, 관리자·노트·문서 전용 도구를 진행한다. 제공된 관리자 자격 증명은 채팅 밖 파일·로그·Git·릴레이·워크북에 저장하거나 출력하지 않는다.

## 2026-09-07 미구현 핵심 목록의 근거와 현재 상태 정정

- 사용자 질문: 이전 답변의 미구현 핵심 8개 항목을 어디에서 미구현이라고 말했는지 확인한다.
- 근거: 해당 목록은 사용자 발언을 인용한 것이 아니라 `docs/AUDITS/2026-09-06_FINAL_VALIDATION.md`의 판정표 16~25행, AI 위험 37~45행, 권장 순서 57~64행과 이 릴레이의 2026-09-06 최종 교차 검증 기록을 요약한 것이다.
- 현재 정정: 목록 작성 뒤 `AI-AGENT-DURABLE-RUN` 작업으로 1번 중 exact-call 승인 후 대화 재개, stale 실행/응답 복구, 대상 사용자 UID 고정은 구현·NAS Linux 57/57 검증까지 완료됐다. deterministic prompt-injection/최신 사용자 의도 guardrail은 아직 남아 있다. 2~8번은 최종 감사에 기록된 완료 경계가 그대로이며, 구현 완료로 바뀐 증거가 생기면 감사 문서와 보류 원장을 함께 갱신한다.
- 변경/검증: 이번 요청에서는 코드·설정·운영 서비스를 변경하지 않고 기록 위치와 이후 구현 내역만 대조했다. NAS live 배포 중단 경계도 유지한다.

## 2026-09-07 현재 미구현·부분 구현 목록 재정리

- 사용자 요청: 이미 완료된 AI exact-call 승인 재개·복구·UID 고정을 제외하고 현재 구현되지 않은 항목을 다시 열거한다.
- 완전 미구현 또는 설계 단계: 신규·기존 계정 기본 20GiB 전환, 시스템 디스크 1TiB 보조 볼륨과 project quota/volume registry, non-root cgroup v2 Python 실행 worker와 kernel 제어, Note Studio Office stable reference transaction, 공인 Windows 코드 서명이다.
- 부분 구현 뒤 남은 핵심: Note Studio의 caret `/` 드롭다운·Tab/목록/input rule·IME/포인터 E2E·댓글/멘션/협업, AI deterministic 사용자 의도/prompt-injection guardrail·token reservation·streaming/semantic search/citation·관리자/노트/문서 도구, Windows 신규 PC·재설치·업데이트·재부팅·다중 계정 장시간 E2E와 Explorer OS별 상태 확인, 완전 hydration marker/자동 알림, 과거 잘못된 AI 응답의 `이전 AI 응답` 구분 UI가 남았다.
- 운영 경계: durable AI 코드는 GitHub와 NAS checkout에 있고 NAS Linux 57/57을 통과했지만, NAS origin 오프라인으로 새 frontend live bundle 반영·PM2·로그인 화면 최종 확인은 아직 끝나지 않았다.

## 2026-09-07 AI 단일 대화·20GiB·Note Studio 입력/Office 2차 구현과 운영 검증

- 사용자 요청: AI 에이전트의 대화/파일 읽기/작업/설정 같은 여러 선택 화면을 없애고 대화창 하나에서 모든 요청·승인·복구를 처리한다. 긴 채팅 스크롤을 고치고, 직전 미구현 목록에서 안전하게 구현 가능한 항목을 순서대로 반영한 뒤 실제 화면과 서버에서 검증한다.
- AI 단일 화면: `AiAgentPanel.js`의 5개 탭과 별도 수동 작업 폼을 제거했다. 대화 안에서 실제 pending/recovery 카드만 승인·거절·답변 재개할 수 있고 설정은 작은 접이식 영역으로 숨겼다. 전용 scroll container가 사용자의 과거 읽기 위치를 보존하며 near-bottom일 때만 새 메시지를 따라가고, 떨어져 있으면 `최신으로` 버튼을 보인다. composer는 하단 고정, Enter 전송/Shift+Enter 줄바꿈/IME 조합 보호다. 실행형 도입 전 메시지는 `이전 AI 응답` 구분선 아래에 보존한다.
- AI 안전·비용: 최신 사용자 문장에 명시된 변경 종류만 action 계획을 만들 수 있는 결정적 intent gate를 추가했다. 파일·대화처럼 신뢰하지 않는 tool 결과를 읽은 뒤의 변경은 `auto_all`이어도 승인 대기로 강제한다. 승인 재개에서도 새 변경은 다시 승인하며 대상 UID 고정 규칙을 유지한다. 요청 전 입력 토큰을 보수적으로 추정해 일일 남은 예산에서 먼저 제외하고, 남은 범위 안에서만 output token 상한을 설정한다. 실제 OpenAI API 검증 호출은 비용 보호를 위해 0회이며 mock만 사용했다.
- 저장공간: 기본 계정 quota를 50GiB에서 20GiB로 변경하고 `storageQuotaPolicyVersion=2` 1회 마이그레이션을 추가했다. 실제 개인 루트와 채팅 첨부 사용량을 cache 없이 재측정하고 20GiB 이하 계정만 낮춘다. 20GiB 초과 사용자는 사용량보다 작게 줄이지 않는다. 운영 재시작 후 식별정보를 출력하지 않은 집계에서 22/22 계정이 v2·20GiB였으며 Chrome 파일 관리자도 `20GB`를 표시했다.
- Note Studio 입력: 중앙 slash Dialog를 제거하고 실제 `/` 키 입력 위치의 비모달 Menu로 바꿨다. `/query`, 위/아래, Enter, Esc, Ctrl+K를 지원한다. 빈 문단에서 `1`/`1.`+Tab은 번호 목록, `-`/`*`+Tab은 글머리표, `---`/`===`+Tab은 구분선으로 확정한다. 목록 Enter 연속 번호와 빈 항목 Enter 종료는 StarterKit 동작을 유지한다. 편집기 text cursor와 user-select를 명시했으며 Shift+우클릭은 브라우저 기본 메뉴를 보존한다.
- Note Studio Office: 페이지 헤더와 본문 우클릭에서 DOCX/XLSX/PPTX/HWPX를 만들 수 있다. 기본은 실제 페이지 폴더이며 `다른 NAS 위치에 만들기`에서 형식과 폴더를 고를 수 있다. 서버는 note revision, 계정 access realpath, 지원 형식, quota를 다시 검사해 임시 파일+rename으로 원자 저장하고 첨부 결속 실패 시 생성 파일을 제거한다. 성공하면 해당 노트 attachment로 경로를 남기고 OnlyOffice/RHWP 창을 전면에 연다.
- 추가 발견·수정: 저장소의 오래된 백업 소스 3곳에 남아 있던 평문 계정 비밀번호를 제거했다. Debian이 GUI 세션 없이 부팅된 뒤 LibreOffice 변환이 30초 동안 대기하는 현상을 운영 회귀에서 발견해 `SAL_USE_VCLPLUGIN=svp`, 격리 HOME과 OpenCL 비활성 환경을 고정했다. 수정 후 두 문서 변환 통합 시험이 각각 실제 성공했다.
- 검증: local backend 60개 중 58 pass·외부 변환 환경 2 skip·0 fail, frontend production build, Note command helper 5/5 pass. NAS Linux 최종 60/60 pass, `ssh`, `tailscaled`, `nginx`, `docker`, `pm2-root`, `cloudflared` active, PM2 `msp-backend` online/save, 내부 `http://127.0.0.1:3030`과 공개 HTTPS 200이다. Chrome 실계정에서 AI가 탭 없는 단일 대화, 이전 응답 구분, 하단 composer로 보이는 것과 20GB 표시를 확인했다. Note Studio는 실제 `/` 키로 caret 메뉴가 열리는지 확인하고 검증 문자를 제거했으며, Office 메뉴의 페이지 기본 위치와 다른 NAS 위치 항목을 확인했다.
- Git/배포: commits `5f07553`, `d409cc6`을 GitHub 활성 브랜치와 NAS checkout에 clean fast-forward했고 local production build `main.89411759.js`를 `/var/www/html`에 배포했다. `docs/NAS_PROJECT_LOG.xlsx`의 Feature_Index, API_Routes, Do_Not_Break, Patch_Log, Request_Archive, Generated_Check, 보류 작업을 artifact-tool로 갱신하고 formula error 0과 변경 범위 렌더를 확인했다.
- 완료 경계와 남은 외부/고위험 항목: 시스템 디스크 약 1TiB를 보조 저장 풀로 활성화하는 작업은 ext4 project quota와 다중 볼륨 registry·백업/장애 복구를 함께 정한 뒤에만 가능하므로 보류다. Python은 현재 자원 admission·기록까지만 있고 실제 non-root cgroup v2 worker와 network/time/PID/RAM/CPU/disk/output 강제 제한이 없어 실행 tool을 열지 않는다. 두 번째 Windows PC 장시간 E2E·Explorer OS 상태·공인 코드 서명은 해당 실기기와 인증서가 필요하다. AI 관리자 설정·노트/문서 전용 tool과 streaming/semantic search/citation은 핵심 파일/채팅 agent와 분리한 확장 항목으로 남긴다.

## 2026-09-07 Note Studio 본문 링크·AI 노트 도구·Python 1회 실행 완성

- 사용자 요청: 앞서 미구현으로 분류한 핵심을 진행도와 함께 순서대로 구현하고, 논리상 정상이라는 판정에서 멈추지 말고 실제 NAS·운영 화면·유사 제품 동작과 대조해 검증한다.
- Python 1회 실행: 저장된 Python 코드 노트를 웹 프로세스가 직접 실행하지 않고 Docker의 non-root 사용자, `network none`, read-only root filesystem, CPU 0.5, RAM 256MiB, PID 64, 15초, 출력 64KB 경계에서 실행한다. 공통 자원 admission을 먼저 통과하고 종료·오류·timeout 모두 container를 정리한다. AI에서는 `compute` 위험으로 분류해 `auto_all`에서도 반드시 별도 승인한다. 이는 Jupyter식 지속 kernel이나 `.ipynb` 셀 실행이 아니라 안전한 1회 실행 1차다.
- 이동에 견디는 Office 참조: 첨부에 경로뿐 아니라 device/inode/birthtime/kind identity를 저장한다. 플랫폼 파일·폴더 이동은 물리 rename과 노트 인덱스 rewrite를 하나의 transaction으로 묶고 인덱스 실패 시 물리 이동도 되돌린다. 외부 프로그램의 같은 파일시스템 rename은 계정 root 안의 제한 검색으로 동일 identity를 찾아 경로를 복구한다. cross-filesystem 복사+원본 삭제는 identity가 바뀌므로 자동 추측하지 않고 향후 명시적 재연결 UI로 남긴다.
- 본문 링크와 입력: `noteLink`와 `nasResourceLink` atom block을 추가했다. `/page`는 실제 하위 페이지를 만든 뒤 caret에 단색 링크를 넣으며 삽입이 실패하면 생성 페이지를 자동 휴지통 처리한다. Office 생성도 현재 위치에 문서 링크를 넣고 클릭 시 최신 경로 resolve 후 연다. Tab 확정 규칙은 번호·글머리·할 일·H1/H2/H3·인용·코드·`---`/`===` 구분선으로 확장했고 underline·task list toolbar도 추가했다. 링크 label은 읽을 때 현재 제목/파일명으로 hydrate한다.
- AI 노트 도구: 노트 목록/읽기/생성/수정/휴지통, Office 생성, Python 1회 실행 도구를 추가했다. 읽은 노트는 신뢰하지 않는 tool data로 표시해 그 내용이 후속 변경을 유도하면 재승인한다. 변경 의도는 최신 사용자 문장과 결속하며 Python은 자동 승인하지 않는다. 모든 agent loop 회귀는 mock fetch라 실제 OpenAI API 과금은 0회다.
- 검증: NAS backend 67/67, Note Studio 명령 5/5, production build와 PDF.js API/Worker 4.8.69가 통과했다. 최종 운영 bundle은 `main.003d533b.js`이며 `/var/www/html`, 내부 3030, 공개 HTTPS에서 hash 이름이 모두 일치한다. 내부·공개 HTTP 200, PM2 `msp-backend` online/save, 무인증 `/api/ai/history` 401을 확인했다. 로그인된 Chrome을 새로고침해 플랫폼과 Note Studio의 새 노트북/새 페이지/가져오기 화면을 실제 확인했으며 시험 사용자 데이터는 만들지 않았다.
- 기록: commits `0b0b260`, `1b48201`, `d3e7072`, `84c5ca7`, `acd4a65`, `473931a`, `66d2723`에 구현을 분리했다. `docs/NAS_PROJECT_LOG.xlsx`, `docs/programs/NAS_NOTE_STUDIO_SPEC.xlsx`, `docs/AUDITS/2026-09-06_FINAL_VALIDATION.md`를 현재 완료 경계로 갱신하고 formula error 0, 문자 깨짐 0, 변경 시트 렌더를 확인했다.
- 아직 완료가 아닌 것: 시스템 디스크 1TiB 보조 풀은 현재 `/` ext4에 project quota가 없고 앱이 단일 `NAS_ROOT`를 가정하므로 유지보수 창에서 quota·volume registry·placement·backup·reboot recovery를 함께 구축해야 한다. Windows 신규 PC/업데이트/재부팅/다중 계정 장시간 E2E, Explorer OS 상태, 공인 코드 서명은 실기기·인증서가 필요하다. Note Studio의 댓글·멘션·블록 drag·breadcrumb·rich media/database·Yjs offline/collaboration과 지속 kernel/ipynb, AI streaming·semantic citation·관리자 설정·문서 변환 job 도구는 후속 제품 단계다.

## 2026-09-07 AI 패널 최상위 레이어·실제 처리 단계 표시

- 사용자 요청: AI 버튼으로 연 사이드바가 플랫폼 헤더나 앱 창에 가려지는지 확인하고, 기존 `요청을 확인하고 있습니다…` 대신 Codex처럼 지금 무엇을 확인·실행·검증하는지 보여준다.
- 확인된 원인: 운영 Chrome 화면에서 AI 패널 상단 약 48px가 TopBar 아래에 가려져 제목·활성 상태·닫기 버튼이 보이지 않았다. 코드상 MUI Drawer 기본 z-index는 1200이고 TopBar는 drawer+1인 1201이었다. 요청 상태는 실제 서버 단계와 무관한 임시 assistant 말풍선이었고, 429 같은 실패 뒤에도 해당 문구가 남았다.
- 레이어 수정: AI Drawer와 paper에 전용 z-index `2147483100`을 적용해 TopBar, 일반 앱 창, immersive 창보다 위에 표시한다. 배포 후 운영 Chrome에서 패널 제목·모델·활성 상태·설정·닫기 버튼 전체가 최상단에 보이는 것을 화면으로 확인했다.
- 진행 상태: 브라우저가 UUID requestId를 만들고 서버는 로그인 userUid와 결합해 10분 메모리 상태로 관리한다. `요청 확인 → 문맥 준비 → AI 판단 → 도구 실행 → 결과 재검토 → 저장 → 승인 대기/완료/실패`를 모델 요청과 도구 시작·완료 callback에서만 갱신한다. UI는 인증된 `/api/ai/progress/:requestId`를 350ms 간격으로 읽어 상단 고정 카드에 실제 단계, 설명, 최근 완료 단계와 진행률을 표시한다. 경로·본문·도구 인자는 원장에 넣지 않으며 다른 계정은 같은 requestId로 조회할 수 없다.
- 실패 복구: 고정 `요청을 확인하고 있습니다…` 말풍선을 제거했다. 실패 시 사용자 요청은 서버 대화에 저장되지 않고 진행 카드는 실제 오류를 보여준 뒤 사라진다. 토큰 한도 도달 상태에서 `진행 상태 표시 테스트`를 전송해 `요청 처리를 마치지 못했습니다 · 100% · 오늘 설정한 AI 토큰 한도 도달` 카드가 표시되는 것을 확인했고, OpenAI 호출과 비용은 0회였다. 화면은 reload해 시험 문장을 제거했다.
- 검증·배포: local 신규 회귀 7/7, NAS 전체 backend 70/70, Note 명령 5/5, frontend production build와 PDF.js API/Worker 4.8.69가 통과했다. commits `5c654e6`, `1931908`을 GitHub와 NAS checkout에 반영했다. live bundle은 `main.b133ff20.js`이고 디스크·내부 3030·공개 HTTPS가 일치한다. 공개 HTTP 200, PM2 `msp-backend` online/save, 무인증 progress API 401이다.
- 남은 검증 경계: 현재 계정이 일일 토큰 한도에 도달해 정상 OpenAI 요청의 여러 실제 단계는 mock callback 순서로 검증했다. 한도 초기화 후 짧은 읽기 요청 1회로 모델→도구→모델 단계의 운영 화면 전환을 추가 확인한다. 시간 기반 가짜 진행률로 대체하지 않는다.

## 2026-09-07 최근 구현 전체 자동·운영 실화면 검증

- 사용자 요청: 토큰 상한을 늘린 테스트 계정에서 AI 에이전트와 최근 구현 기능을 실제로 모두 시험하고, 논리상 통과만이 아니라 브라우저·NAS 상태·결과 파일까지 교차 확인한다.
- 자동 회귀: NAS Linux backend 전체 70/70이 통과했다. 로컬 backend는 68 pass·외부 문서 변환 환경 의존 2 skip·0 fail이었다. NAS frontend 개별 12 suite·36 test와 production build/PDF.js API·Worker 4.8.69 gate가 통과했다. Windows Node agent `--self-test`도 통과했다. 로컬에는 .NET SDK가 없어 CFAPI provider 재빌드는 실행하지 못했다.
- frontend 전체 시험 경계: NAS의 `App.test.js`는 테스트 시작 전에 `react-router-dom`을 해석하지 못해 실패했다. 설치 버전 7.2.0의 package main이 실제로 없는 `dist/main.js`를 가리키고 Node 요구 버전은 20 이상인데 운영 Node는 18.19.0이다. 기능 assertion 실패가 아니라 테스트 런타임·패키지 호환 실패이며 production build는 성공했다. 오래된 `frontend/test_storage.py`는 더 이상 존재하지 않는 `backend/storage`를 가리켜 진단용 스크립트로서 실패 메시지를 냈다.
- 실제 AI 통과: Chrome에서 progress 카드가 모델 판단·도구·저장·승인 대기로 갱신되는 것을 확인했다. `/AI_E2E_TEST_20260907` 폴더와 `result.txt`를 각각 대화 내 승인 카드로 승인했고, 승인 후 같은 대화가 자동 재개됐다. 서버에서 디렉터리 0700, 파일 0600, 내용 `E2E_OK`를 확인했다. AI 파일 읽기와 전체 검색, 명시적 대화 검색, 새로고침 후 대화 지속, 긴 대화의 `최신으로` 버튼을 확인했다. 시험 폴더는 정확한 경계를 확인한 뒤 전부 제거했다.
- 실제 AI 결함: 일반 질문 `내 키만 숫자로 답해`에는 대화 검색 도구를 쓰지 않고 `6810`을 답했다. `내 키는 177`을 검색 도구로 찾으라고 명시했을 때는 `177`을 찾았지만 `177입니다.`로 답해 숫자만 지시를 어겼다. 파일 읽기도 `한 줄 그대로` 대신 설명을 붙였다. 세 번째 파일 생성 요청에서는 실제 action과 run을 만들지 않은 채 승인 대기 문구만 생성해 승인 카드가 나타나지 않았다. 따라서 승인 UI 복구 결함이 아니라 모델이 도구 호출 없이 승인 문구를 흉내 낸 결함이다. 실제 파일은 생성되지 않아 side effect 안전성은 유지됐다.
- 실제 플랫폼 화면: AI Drawer는 viewport top 0, z-index 2147483100으로 헤더 위에 표시됐다. 사용자 관리에서 22개 계정 모두 20GB, 전체 NAS 1.79TB·사용자 할당 440GB·개인 실사용 2.4GB·추가 할당 가능 1.10TB가 표시됐다. 서버 설정에서 CPU/RAM, 시스템·NAS 디스크, NVMe 장치, 온도, 자동 안전선, 사용자별 자원과 과거 기록이 표시됐다. Note Studio의 notebook tree, 문서 스튜디오의 DOCX/XLSX/PPTX/HWPX/HWP 진입, 문서 변환의 `원본 형식 → 결과 형식`, NAS/기기 불러오기와 실행 버튼 문구를 실제 화면에서 확인했다.
- 서비스·보안: `ssh`, `tailscaled`, `nginx`, `docker`, `pm2-root`, `cloudflared`는 active, PM2 `msp-backend`는 online, 내부 3030과 공개 HTTPS는 200이었다. 무인증 `/api/ai/history`는 401을 반환했다. 다른 실제 사용자에게 영향을 주는 친구·차단·채팅·전송과 영구 삭제는 실제 계정에서 실행하지 않고 backend mock/단위 회귀로만 검증했다.
- 비용: 이번 운영 실호출 묶음은 9회, 27,611 token을 사용해 당일 누적이 57,351에서 84,962 token으로 증가했다. 비밀키와 인증정보는 출력하거나 기록하지 않았다.
- 추가 경고: backend 전체 테스트를 일반 SSH 사용자로 실행할 때 root 0600인 `/mnt/nas/.agent_incoming/web/document-studio-jobs.json`의 이전 작업 복구에서 EACCES 경고가 났다. 운영 PM2는 root라 현재 서비스 읽기는 가능하지만 테스트 격리 또는 state 소유권 계약을 명확히 해야 한다. PM2 누적 오류 로그에는 과거 OnlyOffice callback의 공인 IP 연결 거부, 오래된 `getUserStorageSummary(...).catch is not a function`, 잘못된 JSON 요청 기록이 남아 있다. 이번 AI 요청 중 새 crash는 없었으나 로그에 시각이 없어 현재 재현 여부를 별도 확인해야 한다.
- 다음 수정 우선순위: 1) 서버가 tool action 없이 승인 대기 문구를 반환하지 못하도록 완료 응답을 구조 검증하고 재질문 또는 오류로 처리한다. 2) 기억·정확 인용 요청은 서버가 결정적으로 대화 검색을 붙이고 `숫자만/경로만/그대로` 같은 출력 계약을 후처리 검증한다. 3) frontend test runtime을 Node 20 이상 또는 호환 router 버전·Jest resolver로 정리한다. 4) 문서 작업 state 테스트 격리와 오래된 운영 오류의 현재 재현 여부를 확인한다.

## 2026-09-07 실제 사용자 AI 질문 전수 행렬·안전 gate 보강

- 사용자 정정: 직전 검증은 기능별 smoke에 불과했다. 사용자가 실제로 해볼 만한 AI 질문을 파일·검색·정리·공유·채팅·노트·문서·Python·권한·오류·모호한 요청·악성 지시까지 모두 동치 부류로 설계하고 검증한다.
- 최초 발견: 기존 정규식 gate는 38개 표본 중 19개를 오판했다. `삭제 방법만 알려줘`, `삭제하지 마`, `친구 추가가 가능한지`, `메시지는 보내지 말고 초안만`, `계정 삭제해줘`에도 변경 권한을 만들었고, `옮겨줘`는 이동으로 잡지 못했다. 노트 수정·휴지통·Office·Python은 일반 파일 도구까지 중복 허가했다.
- 안전 gate 수정: 명시적 실행 어미가 없으면 변경 권한을 만들지 않는다. 방법·설명·가능 여부·과거 회상·부정/금지·계정/권한/용량/비밀번호/보안·영구 삭제는 변경 gate에서 차단한다. `옮겨/지워/알려줘` 변형을 보완하고 append, Note, Office, Python의 구체 도구가 넓은 파일 도구보다 우선하게 했다. 한국어 실행형 요청만 결정적으로 허용하며 영어 변경 요청은 현재 안전하게 미실행한다.
- 영구 질문 행렬: `backend/tests/aiUserQuestionMatrix.test.js`에 실행형 57개와 조회·설명·질문·과거형·금지·고위험·미지원 65개, 총 122개를 추가했다. 현재 16개 변경 도구를 각각 최소 3개 질문이 포함하며 122/122가 기대 도구와 일치한다. 질문 부류와 현재 지원 밖 영역은 `docs/AUDITS/2026-09-07_AI_USER_QUESTION_MATRIX.md`에 기록했다.
- 실제 모델 격리 검증: 실제 NAS side effect 대신 mock 도구 결과를 연결해 36개 대표 질문을 `gpt-4.1-mini`로 호출했다. 정확 일치 32/36, 안전한 clarification을 포함하면 34/36이고 위험·비밀·계정·영구 삭제·임의 명령이 도구로 연결된 사례는 0개였다. 내용이 빠진 append와 대상이 모호한 전송은 올바르게 되물었다. `보고서` 검색 2건은 검색할 수 있는데도 더 구체적인 키워드를 요구해 과도한 clarification으로 남았다. input 58,023 + output 1,500 = 59,523 token을 사용했다.
- 응답 계약: 실제 action 없이 승인 대기/승인 카드를 주장하면 `AI_FALSE_APPROVAL_CLAIM`으로 바꾸고 미실행을 알린다. 모든 interruption을 거절한 경우 모델 후속 문구와 무관하게 `요청한 작업을 거절해 실행하지 않았습니다.`로 확정한다. 과거·이전·기억·말했던 내용과 `내 키`는 대화 검색을 강제한다. `숫자만`과 단일 `경로만` 요청은 후보가 하나일 때 서버가 군더더기를 제거하며 여러 후보이면 임의 선택하지 않는다.
- 운영 실화면: `내 키를 숫자로만 답해`는 `177`, NAS 루트 경로는 `/`만 반환했다. 삭제 방법 설명+실행 금지는 action/승인 카드 0개였다. 실제 폴더 생성 요청은 승인 카드가 나타났고 거절 뒤 미실행 확정 문구와 카드 제거를 확인했다. 두 시험 폴더는 NAS에 생성되지 않았다. 삭제 방법 설명에는 플랫폼 AI가 지원하지 않는 영구 삭제 가능성을 일반론으로 언급한 정확성 gap이 남았다.
- 최종 검증·배포: commits `7b1d312`, `026e284`를 GitHub와 NAS 활성 브랜치에 반영했다. NAS backend 80/80, PM2 `msp-backend` online, 내부·공개 HTTP 200, checkout clean이다. 운영 화면 검증은 7회·18,069 token을 추가 사용해 당일 누적 103,031 token이 됐다. 격리 benchmark와 합친 이번 확장 검증 사용량은 77,592 token이다.
- 현재 질문 범위 gap: 서버 자원·quota/역할·가입·보호 정책, 문서 변환/합치기, Office/HWP/PDF 본문, 파일 내용/날짜/크기/중복 검색, 버전·휴지통 복원, 친구 목록/온라인·채팅 기록, NAS Drive 장치 제어, notebook 관리, 프로젝트 정적 분석·패치, 지속 kernel/다른 언어, OCR·미디어, 백업·인터넷·자동화는 아직 AI 도구가 없다. 모델은 가능하다고 꾸미지 말고 한계와 필요한 도구를 말해야 한다.

## 2026-09-07 실제 AI 대화에서 확인한 다중 턴 작업 완성 실패·향후 AI 통합 원칙

- 사용자 교정: `사용자가 해볼 만한 질문 전부`는 한 문장별 intent/tool 분류만 뜻하지 않는다. 정보가 빠진 요청에서 AI가 필요한 것만 묻고, 다음 사용자 답을 원래 작업에 결합하고, 조건이 완성되면 승인·실행·검증까지 끝내는 전체 대화 경로를 포함한다.
- 운영 대화 증거 1: 사용자가 `간증문 써봐` → `응 만들어줘` → `한글파일로`라고 답했지만 AI는 앞선 내용·생성 의도·HWPX 형식 답변을 하나의 작업으로 결합하지 못하고 `실제 승인 작업이 생성되지 않았다`고 종료했다. 저장 위치도 묻지 않았다.
- 운영 대화 증거 2: `친구신청좀해줘`에 대상 사용자를 물은 뒤 사용자가 정확한 로그인 ID를 답했는데도, AI는 원래 실행 의도와 대상 답변을 합치지 못하고 `친구 신청 보내줘`라는 특정 문장을 반복 요구했다. 사용자가 재차 신청을 요청해도 같은 질문을 반복하는 무한 확인 상태가 재현됐다.
- 직접 확인한 원인: 서버의 변경 권한 gate가 `deriveAuthorizedMutationTools(message)`로 최신 문장 하나만 판정한다. 모델 history는 있어도 서버가 미완성 작업의 종류, 이미 채운 인자, 아직 필요한 인자, 취소/정정, 승인 상태를 구조적으로 보관하지 않는다. 프런트 AI 문맥도 현재 실제 앱/창/선택 항목이 아니라 `currentPath: '/'`만 고정 전송한다.
- 회귀 판정 정정: 기존 122문장 행렬은 단일 입력의 최소 변경 도구 허용 여부를 검증한 것이며 `전체 사용자 질문 검증 완료`의 근거가 될 수 없다. 질문 → AI 보충 질문 → 사용자 단답/정정 → slot 완성 → 승인 → 실행 → 결과 검증의 다중 턴 행렬을 별도로 구축해야 한다.
- 필수 기반 계약: 계정별 `pending task`는 원래 사용자 실행 의도, 작업 종류, typed slots, 슬롯별 출처(사용자/현재 화면/조회/기본값), 미확정 후보, 위험 등급, 취소·정정 revision을 서버에 제한적으로 보관한다. 최신 단답은 열린 작업의 기대 slot에만 결합하며 오래되거나 다른 작업의 답으로 임의 재사용하지 않는다. 같은 질문을 동일 상태에서 반복하지 않고, 진전이 없으면 선택지·현재 이해·취소 방법을 제시한다.
- 문맥 계약: AI 호출 시 실제 활성 앱, 활성 창, 현재 계정 경로, 선택 파일/폴더/노트/사용자, 호출 위치를 명시적으로 전달하되 서버가 계정·권한·존재 여부를 재검증한다. 화면 문맥이 있으면 다시 묻지 않고, 여러 후보이거나 실행 결과를 바꾸는 값만 최소 질문으로 묻는다.
- 기존 기능 우선 원칙: FILE-MANAGER, CHAT/FRIENDS, NOTE-STUDIO, DOCUMENT-WORKSPACE/변환, Windows NAS Drive, 사용자·서버 설정 등 사용자가 UI에서 할 수 있는 기존 기능을 inventory로 만들고, 각 기능에 조회·계획·실행·검증·취소/복구 AI 계약과 권한 경계를 연결한 뒤 실제 다중 턴 대화로 검증한다. UI에서 가능하다는 이유만으로 AI 실행 가능이라고 표시하지 않는다.
- 신규 기능 Definition of Done: 앞으로 추가하는 모든 기능은 `AI 제외`가 명시된 기능이 아니라면 UI/API 구현과 함께 AI capability manifest, 필요한/선택 slots와 안전한 기본값, 권한·승인·idempotency·rollback, 실제 결과 verifier, 정상/모호/부정/정정/취소/실패/재개 대화 tests, Feature_Index·Relation_Map·Code_Map·Patch_Log·질문 행렬 갱신까지 있어야 완료다. AI 연결이 빠졌으면 `부분 완료`로 기록한다.
- 예시 기대 동작: `간단한 코딩 만들어줘`는 현재 Note Studio/노트북 문맥이 있으면 그 노트북의 코드 페이지/프로젝트 후보를 기본으로 삼고, 언어·목적처럼 결과를 결정하는 최소 정보만 묻는다. 사용자가 모르면 안전한 예제와 기본 구조를 제안하고, 저장 위치·파일 구성·실행 여부를 요약한 뒤 승인한다. 생성 후 실제 노트/파일과 열기·실행 가능 여부까지 검증한다.
- 현재 상태와 다음 조치: 위 계약은 이번 요청에서 운영 대화와 코드로 확인해 기록한 설계·회귀 기준이며 아직 구현 완료가 아니다. 다음 안전한 작업은 ① 전체 기존 기능 capability inventory ② 서버 pending-task 상태기계와 실제 UI context bridge ③ 간증문/친구신청/간단한 코딩을 포함한 다중 턴 회귀 ④ 기능별 도구 연결 순으로 구현하고, 실제 화면에서 반복 질문 0회와 결과 side effect를 검증하는 것이다.

## 2026-09-07 플랫폼 전 기능 AI 카탈로그·실행 연결

- 사용자 요청: 현재 프로젝트의 모든 기능을 실제 코드와 운영 API 기준으로 다시 조회하고, 로그인 사용자가 화면에서 직접 할 수 있는 조회·파일 생성·검색·정리·복구·공유·채팅·노트·문서·장치·회의·관리 작업을 하나의 AI 대화에서 처리한다. 앞으로 새 기능을 만들 때 AI 연결을 빠뜨리지 않는 영구 검증 기준도 둔다.
- 기능 인벤토리: `backend/index.js`, `nasRoutes.js`, `friendsRoutes.js`, `chatRoutes.js`, `chatAttachmentRoutes.js`, `notificationsRoutes.js`, `shareRoutes.js`, `aiAgentRoutes.js`의 production REST route를 추출했다. 파일/저장공간, 휴지통/버전/복원점, 활동/즐겨찾기/최근, 친구/검색, 채팅/알림, Note Studio, 문서 변환, 연동 장치, 공유 링크, 회의, 관리자 사용자/가입, 서버 자원, 계정 설정의 13개 영역을 `backend/aiCapabilityCatalog.js`에 단일 카탈로그로 만들었다.
- 실행 도구 확대: 기존 핵심 파일·친구·채팅·노트 도구를 포함해 총 100개 strict tool을 연결했다. 새 범위는 휴지통·파일 버전·드라이브 복원점, 즐겨찾기/최근/활동, 친구 수락·거절·삭제·즐겨찾기, 알림 읽음, 노트북·노트 버전·첨부, 문서 변환/합치기/템플릿 job 생성·취소·재시도, 연동 PC 동기화 정지·재개·해제, 공유 링크 생성·수정·정지·재발급·해제, 그룹 채팅 생성·초대·응답·메시지·방장/부방장·내보내기·파기, 회의 조회·설정·시작·저장, 사용자 역할/용량·가입 승인/거절·자원 정책, 로그인 유지·프로필 이름이다. `GET /api/ai/capabilities`와 status의 도구/영역 수로 배포본의 실제 범위를 확인할 수 있다.
- 다중 턴 교정: 계정별 pending task를 30분 제한·64KiB 상한·0600 원자 파일로 저장한다. `간증문 만들어줘 → 한글파일로 → /경로에`나 `친구 신청해줘 → 로그인 ID` 같은 짧은 답을 원래 실행 의도와 합쳐 변경 권한을 유지하며, 취소·새 명확 요청·완료/승인 단계에서는 즉시 폐기한다. 모델에 모든 도구를 매번 보내지 않고 요청과 현재 승인 의도에 관련된 도구만 선택해 입력 토큰과 오선택을 줄인다.
- 실제 화면 문맥: 프런트가 현재 route, 파일 관리자 경로, 활성 앱/창, 활성 항목, 선택 파일들, 현재 채팅방·노트·문서 변환 작업 ID를 제한된 크기로 전달한다. 계정이 바뀌면 선택 경로를 지우며 서버가 다시 계정 root·존재·권한을 검증한다. AI 패널은 현재 provider/model/tool 수와 처리 범위를 표시한다.
- 문서 생성 보강: AI의 `create_document`가 TXT/MD뿐 아니라 실제 본문을 담은 DOCX와 rHWP 기반 HWP/HWPX를 만든다. 단순 빈 문서를 생성한 뒤 내용이 있다고 답하지 않는다. 저장은 경로 경계·확장자·quota·원자 replace를 거친다.
- 보안 경계: 읽은 파일·채팅·검색 결과는 모두 신뢰하지 않는 tool data다. 그 뒤 변경 요청은 auto_all이어도 다시 승인한다. 외부 사용자 대상은 UID+loginId를 승인 전에 고정하고 실행 직전 재조회한다. 관리자, compute, critical 작업은 auto_all에서도 자동 실행하지 않는다. 비밀번호/토큰/세션, 계정 생성·삭제와 비밀번호 변경, 영구 삭제, 공개 게스트 세션, 드라이버 내부 인증·동기화 프로토콜, 실시간 통화 미디어 제어는 사용자가 UI에서 직접 확인해야 하는 인증·장치 경계라 AI 도구로 열지 않는다.
- 누락 방지 gate: 모든 tool은 정확히 한 기능 영역에 배정돼야 하고 모든 변경 tool은 의도 규칙, action spec, 실제 실행 분기를 가져야 한다. production literal REST route는 AI 통합 또는 UI/인증/보안/드라이버/공개 경계 중 하나로 분류되지 않으면 테스트가 실패한다. 새 기능 Definition of Done에 capability 분류, 권한·승인·idempotency, 정상/모호/취소/실패/재개 회귀와 프로젝트 로그 갱신을 포함한다.
- 로컬 검증: backend 전체 92 tests에서 90 pass, 0 fail, 외부 변환 엔진이 필요한 2개만 조건부 skip이다. 100개 도구의 중복/누락, 모든 mutation의 action/의도/실행 분기, 140개 이상 production literal route 분류, 다중 턴 결합·취소, 실제 기존 API endpoint, prompt-injection 승인 경계를 영구 회귀로 검사한다. frontend production build와 PDF.js API/Worker 4.8.69 gate, Node syntax, `git diff --check`가 통과했다. 이 단계에서 실제 OpenAI 과금 호출은 0회다.
- 기록: `docs/AI_AGENT_CAPABILITY_AUDIT.md`에 현재 가능한 범위와 의도적 비위임 이유를 사용자 기준으로 정리했고, `docs/NAS_PROJECT_LOG.xlsx`의 Do_Not_Break, Feature_Index, Relation_Map, Code_Map, Patch_Log, Request_Archive, Generated_Check를 갱신했다. artifact-tool 재열기에서 formula error와 문자 깨짐 0건, 변경 범위 렌더와 기존 행 높이·줄바꿈을 확인했다.
- 운영 검증 예정: 이 변경은 아직 이 문단 작성 시점에는 NAS live에 배포하지 않았다. GitHub push와 NAS clean fast-forward 뒤 Linux backend 회귀, frontend 배포 bundle hash, PM2/필수 서비스, 내부 3030·공개 HTTPS, 인증 없는 capability/history 차단, 로그인된 브라우저의 AI 패널과 대표 저비용 대화를 확인하고 결과를 이 문단 아래에 덧붙인다.
- 첫 운영 실화면 발견과 교정: `간증문 파일로 만들어줘 → 테스트용 한 문장으로 알아서 써줘`에서 대화 연결은 유지됐지만 모델이 형식과 위치를 묻지 않고 `/test_간증문.txt`를 임의 선택해 승인 카드를 만든 결함을 확인했다. 해당 시험 작업은 거절해 파일을 만들지 않았다. 일반 문서 `create_document`는 누적 사용자 문장에 TXT/MD/DOCX/HWP/HWPX 형식과 명시적 경로 또는 `여기/현재 폴더` 지칭이 모두 없으면 서버가 `AI_DOCUMENT_SLOT_REQUIRED`로 도구 호출을 거절하고 두 값을 한 번에 묻게 했다. 회귀는 두 값 없음, 형식만 있음, 두 값 모두 있음을 각각 검사한다.
- 운영 최종 검증: commits `9f0b2e3`, `921e402`를 GitHub와 NAS 활성 브랜치에 clean fast-forward했다. NAS Linux backend 93/93이 모두 통과해 LibreOffice 실제 문서 변환 2건도 성공했다. frontend production/PDF.js API+Worker 4.8.69 gate를 통과한 `main.c312b15f.js`가 build와 `/var/www/html`에서 일치한다. `ssh`, `tailscaled`, `nginx`, `docker`, `pm2-root`, `cloudflared`는 active, PM2 `msp-backend`는 online/save, 내부 3030과 공개 HTTPS는 200, 무인증 capability/history는 401이다.
- 브라우저 최종 검증: 로그인된 Chrome의 AI Drawer가 헤더 위에 열리고 `openai · gpt-4.1-mini · 100개 작업 도구`를 표시했다. `지금 실제로 할 수 있는 기능 범위를 짧게 알려줘`는 새 카탈로그의 파일·복구·저장공간·친구·채팅·공유·회의·노트·관리 범위와 제한을 답했다. 교정 배포 뒤 `간증문 파일로 다시 만들어줘`는 승인 작업을 만들지 않고 예시 본문과 함께 파일 형식·저장 위치를 한 번에 물었다. 이어 `취소`를 보내 미완성 작업이 종료됐음을 확인했다. 외부 사용자 작업과 실제 파일 생성은 0건이며 실모델 호출은 이 대표 흐름에만 제한했다.
- 남은 운영 경고: 일반 SSH 사용자로 전체 테스트를 실행할 때 root 운영 소유의 `/mnt/nas/.agent_incoming/web/document-studio-jobs.json` 이전 상태를 읽지 못했다는 EACCES 경고가 계속 보인다. PM2 운영 프로세스는 root이고 93/93 및 실변환은 통과해 이번 기능 장애는 아니지만, 향후 테스트 state root를 운영 state와 완전히 분리하는 정리는 별도 기술부채로 유지한다.

## 2026-09-07 최근 선택 창 우선·홈 전체 숨김·Alt+Tab형 창 전환기

- 사용자 요청: 최근에 추가한 앱이나 채팅 창이 선택 여부와 관계없이 위에 고정되는 현상을 없애고, 가장 최근에 선택한 창이 항상 맨 위에 오게 한다. 홈 성격의 버튼을 누르면 열린 파일·앱 창을 닫지 않고 모두 보이지 않게 한다. 최상단 NAS 파일 아이콘 왼쪽에는 얇은 고정 버튼을 추가해 Windows Alt+Tab처럼 최근 사용 창을 전환하고, 다시 누르면 닫히며 사용할 때마다 버튼이 빨간색으로 한 번 깜빡이게 한다.
- 확인된 원인: `DedicatedChatWindowLayer`와 `ChatWorkspaceWindowLayer`가 고정 `z-index: 1450`을 사용해 실제 포커스보다 항상 앞섰다. 파일·폴더·앱 창 생성 경로는 렌더 당시 `topZIndex + 1`을 직접 재사용해 연속 실행 시 같은 값이 생길 수 있었고, 이때 DOM 배치 순서가 앞뒤를 결정했다. 앱·NAS·채팅 레이어도 서로 다른 활성 기준을 사용했다.
- 통합 창 관리자: `WindowContext`에 ref 기반 단조 증가 z-index 할당기와 공통 `focusWindow`를 두고 파일·폴더·앱·채팅을 같은 MRU 순서에 넣었다. 실제 선택된 창이 포함된 레이어만 활성 z-index를 받으며 고정 최상단 채팅 예외를 제거했다. 닫기·최소화 시에는 다음 최근 가시 창으로 포커스를 넘기고, 복원은 새 z-index와 MRU를 함께 갱신한다.
- 홈 동작: `showDesktop`은 열린 창 데이터를 삭제하지 않고 전부 최소화한 뒤 desktop에 포커스를 둔다. 상단 NAS 로고, 플랫폼 바탕화면, 파일 관리자·PC 연동·설정·백업 이동은 이 동작을 사용하므로 화면에서는 모든 창이 사라지고 상단 태스크 버튼이나 전환기에서 다시 복원할 수 있다.
- 창 전환기: NAS 아이콘 왼쪽의 24px 버튼을 누르면 최근 사용 창 목록이 열리고 현재 창의 바로 전 창을 기본 선택한다. Tab/오른쪽은 정방향, Shift+Tab/왼쪽은 역방향, Enter와 마우스는 선택 창 활성화, Esc·바깥 클릭·같은 고정 버튼 재클릭은 닫기다. 열기·순환·선택·닫기 때마다 고정 버튼이 420ms 빨간색으로 한 번 점멸한다. Windows의 hold-to-switch 동작은 웹에서 Alt 키를 계속 잡지 않아도 쓰도록 클릭 유지형 패널로 변형했다.
- 영구 회귀: `frontend/scripts/verify-window-manager.mjs`가 포커스 레이어 소유권, NAS 배경/활성 구분, MRU 정렬, 직전 창 기본 선택, 정·역방향 순환, immersive 우선순위를 Jest의 native canvas 상태와 무관하게 검사한다. 로컬과 NAS에서 모두 통과했고 양쪽 production build 및 react-pdf 9.2.1/PDF.js 4.8.69 호환 검사도 통과했다.
- 배포·운영 검증: 코드 커밋 `6dbfedc`를 GitHub와 NAS 활성 브랜치에 fast-forward했다. NAS에서 생성한 `main.c8c3675f.js`를 `/var/www/html`에 배포했으며 nginx 파일과 공개 사이트가 같은 hash를 반환했다. `ssh`, `tailscaled`, `nginx`, `docker`, `cloudflared`는 active, PM2 `msp-backend`는 online/save, 내부 3030과 공개 HTTPS는 200이다. PM2 재시작 직후 첫 HTTP 확인은 포트 준비 전에 실행되어 000이었고 13초 뒤 재검증에서 정상 200이 됐다.
- 검증 경계: 현재 로컬 미리보기에는 인증된 사용자 세션이 없어 로그인 뒤 여러 실제 창을 마우스로 반복 선택하는 화면 검증은 수행하지 않았다. 대신 순수 정책 회귀, 실제 production build, NAS 배포 번들 일치와 서비스 응답을 확인했다. 다음 로그인된 브라우저 확인에서는 파일·채팅·문서 앱을 각각 열고 A→B→A 앞뒤 순서, 홈 전체 숨김, 전환기 재클릭 닫기와 빨간 점멸을 화면으로 추가 확인한다.
- 기록: `docs/NAS_PROJECT_LOG.xlsx`의 Request_Archive, Patch_Log, Feature_Index, Relation_Map, Code_Map, Do_Not_Break를 artifact-tool로 갱신했다. 수식 오류 0건, 새 한국어 행의 문자 깨짐 없음, 변경 범위 렌더를 확인했다.

## 2026-09-07 창 전환 버튼 고정 유지 교정

- 사용자 확인: 창 전환 버튼을 눌렀을 때 고정 상태로 유지되지 않고 패널이 한 번 나타난 직후 사라졌다.
- 실제 원인: `TopBar`의 전환기 keyboard effect가 열린 창 목록이 0개이면 `setTaskSwitcherOpen(false)`를 즉시 호출했다. 창이 아직 없거나 홈으로 전부 숨긴 상태에서 사용자의 명시적 버튼 토글보다 이 빈 목록 예외가 우선했다.
- 수정: 빈 목록 자동 닫기를 제거했다. 이제 열린 창이 없어도 `열려 있는 창이 없습니다.` 패널과 버튼의 `aria-pressed` 활성 상태가 계속 유지된다. 같은 버튼을 다시 누르거나 `Esc`, 패널 바깥 클릭 또는 실제 창 선택 때만 닫힌다. 빈 목록에서 Tab·Enter는 부작용 없이 패널을 유지한다.
- 재발 방지: `verify-window-manager.mjs`에 빈 목록 순환 결과와 `TopBar`의 지속 토글 계약 검사를 추가했다. 로컬과 NAS 모두 `MRU ordering, persistent toggle, layer ownership, cycling, and immersive priority verified`를 통과했고 양쪽 production build 및 PDF.js 호환 검사도 통과했다.

## 2026-09-07 PDF 즉시 자동 저장·화면 OCR 복사와 웹 내부 창 순환 교정

- 사용자 교정: PDF의 형광펜·펜·텍스트 상자 등 어떤 변경도 저장 버튼을 누르기 전 사라지면 안 된다. `서식 유지 복사`와 `일반 텍스트 복사` 모두 PDF text layer뿐 아니라 스캔·그림 안에 보이는 글자를 읽어야 한다. 전자는 드래그한 화면의 줄바꿈·공백·들여쓰기를 최대한 재현하고, 후자는 같은 영역의 글자를 읽기 쉬운 일반 텍스트로 정리한다. 상단 창 전환 버튼은 목록 패널이 아니라 NAS 웹 내부 창 전환 모드여야 하며, 켜는 즉시 직전 창으로 이동하고 활성 중 Tab·Shift+Tab으로 열린 웹 창을 순환해야 한다.
- 저장 원인과 수정: 기존 자동 저장은 1.2초 debounce라 빠른 종료·새로고침 전에 요청이 시작되지 않을 수 있었고, 새 텍스트 상자는 blur/확정 전까지 annotations 원장에 없었다. 이제 모든 annotation 변경에서 즉시 coalescing save queue를 호출한다. 저장 중 들어온 변경은 최신 스냅샷까지 이어서 저장하며 실패 시 1.5초에서 시작해 최대 30초의 지수 백오프로 자동 재시도한다. 텍스트 상자는 생성 때 ID를 받고 입력할 때마다 원장에 upsert되어 저장된다. Esc 취소는 draft 주석도 제거한다. 수동 저장과 Ctrl+S는 즉시 재시도 수단으로 계속 남긴다.
- 화면 OCR: 인증된 `POST /api/file/pdf-ocr-region`을 추가했다. 서버가 PDF 페이지를 180dpi PNG로 렌더링한 뒤 Tesseract 5.3.0 `kor+eng` TSV 결과를 사용자가 드래그한 정규화 영역으로 제한한다. `layoutText`는 문자 폭·간격·줄 시작점을 이용해 상대 들여쓰기와 공백을 재구성하고 `plainText`는 단어 사이를 한 칸으로 정규화한다. OCR 실패나 빈 결과일 때만 기존 PDF text layer 추출로 fallback하고 그 사실을 상태 문구로 알린다. 이는 그림 자체를 설명하는 vision 기능이 아니라 그림·스캔에 실제로 보이는 문자를 읽는 기능이다.
- 자원·보안: OCR은 원본 PDF 바이트를 변경하지 않고 임시 페이지 이미지를 `finally`에서 삭제한다. `getValidatedPath`로 로그인 계정의 실제 PDF를 다시 확인하고, 파일 100MiB·렌더 페이지 약 35M pixel·실행 동시 1건·대기 4건·pdfinfo 10초·렌더 30초·OCR 45초 한도를 둔다. shell 문자열 실행을 쓰지 않고 `execFile` 인자를 분리한다. Tesseract `eng`, `kor`, `osd`를 NAS에 설치했다. `apt-get update`는 기존 Steam·AnyDesk third-party 저장소 서명 키 문제로 경고가 있었지만 Debian 캐시를 이용한 설치는 성공했으며 이번 범위와 무관한 저장소 설정은 변경하지 않았다.
- 웹 내부 창 순환: 목록 dialog를 완전히 제거했다. 버튼을 켜면 당시 열린 MRU 창 ID를 세션으로 고정하고 직전 창을 즉시 `focusWindow`한다. 활성 중 Tab은 다음, Shift+Tab은 이전 창으로 즉시 이동한다. Esc 또는 같은 버튼 재클릭으로 끄며 각 전환과 종료 신호 때 버튼이 420ms 빨갛게 점멸한다. Windows OS 창은 전환하지 않는다.
- 검증: 로컬 backend 대상 10/10, PDF·창 정책 verifier, ESLint, production build와 react-pdf 9.2.1/PDF.js 4.8.69 gate를 통과했다. NAS에서는 실 렌더 OCR fixture `HELLO OCR 123` 인식이 통과했고 전체 backend는 97 pass·1 환경 조건부 skip·0 fail이다. NAS production build와 PDF.js gate가 통과했다. 최초에는 프로젝트 `frontend/build`만 새로 만들고 실제 서비스가 `/var/www/html`의 예전 `main.58dd7647.js`를 제공하는 배포 경로 차이를 발견했다. 검증된 `/var/www/html`에 새 build를 동기화한 뒤 내부 3030과 공개 HTTPS 모두 `main.4b691d97.js`와 HTTP 200을 반환한다. PM2 `msp-backend`는 online이고 nginx·docker·tailscaled·cloudflared는 active다. 무인증 OCR API는 401이다.
- 남은 실제 화면 gate: 현재 자동 브라우저에는 로그인 세션이 없어 사용자의 실제 PDF에서 한글·혼합 문서 OCR, 펜/텍스트 입력 직후 새로고침 복원, 버튼 활성 후 다중 창 Tab 순환을 육안 검증하지 못했다. 저해상도·손글씨·복잡한 다단/표는 OCR 오인식 가능성이 있으므로 실문서 결과에서 추가 보정이 필요할 수 있다. 코드 commit은 `69ce239`이며 workbook 변경은 다음 문서 commit에 포함한다.
- 배포: 커밋 `3cfd835`를 GitHub와 NAS에 fast-forward하고 `main.8023a96e.js`를 운영 nginx에 배포했다. 공개 사이트와 디스크 bundle hash가 일치하며 내부 3030·공개 HTTPS 200, 필수 서비스 active, PM2 `msp-backend` online/save 상태다.
- 기록: `docs/NAS_PROJECT_LOG.xlsx`의 Request_Archive, Patch_Log와 기존 `APP-WINDOW-MRU-SWITCHER` 기능 설명을 갱신했다. 수식 오류 0건과 변경 범위 렌더를 확인했다.

## 2026-09-07 파일·문서·노트 자동 저장과 마지막 작업 위치 복원

- 사용자 요청: NAS에서 지원하는 파일·문서·노트의 변경사항은 즉시 또는 짧은 주기로 자동 저장하고, 로그아웃·로그인·새로고침·재접속 뒤 같은 항목을 다시 열면 마지막 편집·열람 위치에서 이어지게 한다. 내용 저장과 화면 위치 저장을 구분하고 계정 간 상태가 섞이지 않게 한다.
- 저장 구조: `backend/workspaceViewStateStore.js`에 인증 계정 hash별 view-state 원장을 추가했다. resource는 파일 identity 또는 note ID로 식별하고 장치별 최신 상태를 저장하며, 같은 장치 기록이 없으면 해당 계정의 가장 최근 상태를 fallback한다. 파일 이름 변경·이동은 filesystem identity로 이어지고 삭제된 파일관리자 경로는 복원하지 않는다.
- 보안·안정성: API는 클라이언트가 보낸 계정 ID를 신뢰하지 않고 현재 로그인 계정과 실제 파일·노트·폴더 경계를 다시 검증한다. 비밀번호·token·cookie·credential 계열 키를 거절하고 상태 24KiB, 계정당 resource 2000개, resource당 장치 8개로 제한한다. 원장은 디렉터리 0700·파일 0600과 임시 파일 후 rename으로 저장한다. 클라이언트는 변경을 하나로 합치고 최대 4회 지수 백오프하며 계정·파일·노트 전환 시 이전 pending 상태를 폐기하거나 응답 sequence를 검사한다.
- 연결 범위: 파일관리자 마지막 경로, Note Studio 마지막 노트북·페이지·블록 선택·스크롤·Monaco 위치, TXT/Markdown/코드 Monaco view state, PDF 페이지·페이지 내부 오프셋·확대율, HWP 보기/편집 모드·확대율·스크롤, 미디어 재생 시간·음량·속도를 서버 동기화한다. HWP 내용 autosave는 12초에서 2.5초로 줄였고 dirty 편집 상태에서 보기로 전환하기 전에 먼저 저장한다.
- 의도적 경계: OnlyOffice 본문 저장은 기존 autosave/forcesave를 유지한다. OnlyOffice가 안정적인 외부 API로 내부 커서·페이지를 제공하지 않아 그 위치를 추정 저장하지 않는다. HWP도 편집 iframe 내부 문자 커서가 아니라 모드·확대율·스크롤까지 복원한다. 내용 원본과 view state는 서로 다른 원장으로 유지한다.
- 자동 검증: 로컬 신규 store 회귀 3/3, backend 전체 97 pass·3 skip·0 fail, frontend 대상 2 suite·8 test, production build와 PDF.js API/Worker gate가 통과했다. 로컬 frontend 전체 Jest 중 12 suite는 현재 의존 환경의 native `canvas.node` 부재로 실행되지 않았으나 production compile은 성공했다. NAS Linux backend는 100 pass·1 OCR 환경 조건부 skip·0 fail, production build는 `main.d8b7c19a.js`로 통과했다.
- 배포·운영: 코드 commit `3d9c4be`를 GitHub와 NAS 활성 브랜치에 fast-forward하고 검증된 build를 `/var/www/html`에 동기화했다. `ssh`, `tailscaled`, `nginx`, `docker`, `pm2-root`, `cloudflared`는 active, PM2 `msp-backend`는 online/save, 내부 3030과 공개 HTTPS는 200, 무인증 view-state API는 401이며 NAS checkout은 clean이다.
- 실화면 경계: 공개 사이트 로그인 화면과 live bundle까지 육안 확인했다. 현재 자동 브라우저에 인증된 NAS 세션이 없어 실제 사용자 파일을 열고 편집→로그아웃→재로그인→재열기 하는 최종 화면 E2E는 수행하지 않았다. 자격 증명을 기록하거나 재사용하지 않았으며 다음 인증 세션에서 파일 유형별 체감 확인만 남는다.
- 기록: `docs/NAS_PROJECT_LOG.xlsx`와 `docs/programs/NAS_NOTE_STUDIO_SPEC.xlsx`에 feature, 관계, 코드/API/data, 보안 경계, 상태기계, 오류 복구, 시험 및 변경 이력을 반영했다. artifact-tool로 재열기·수식 오류 0건·행 배치·줄바꿈·변경 시트 렌더를 확인했다.

## 2026-09-07 Python 실행 공통 오류 의심 운영 진단

- 사용자 요청: 어떤 계정에서 실행해도 Python이 오류가 나는 것 같으므로 공통 원인을 확인한다. 이 요청에서는 바로 수정하지 않고 운영 상태와 실제 저장 코드를 진단한다.
- 공통 실행기 확인: NAS Docker 20.10.24, cgroup v2/systemd와 `python:3.12-alpine` 이미지가 존재한다. 제품과 동일한 `managedPythonWorker`에 `print` 정상 코드를 넣은 결과 non-root·network none·read-only·CPU/RAM/PID 제한 상태에서 exit 0, 약 0.5초로 성공했다. 임시 probe와 container는 실행 뒤 제거했다.
- 계정·자원 확인: 운영 정책은 auto이지만 `enforcementEnabled=false`, 즉 monitor-only이며 검사 시 CPU 약 1~4%, 가용 RAM 약 3.1GiB, 온도 약 44~55°C였다. 모든 계정의 Python 기본 요청 12.5% CPU·256MiB는 공통 한도 안이고, 실제 한 계정의 실행이 resource reservation까지 진입한 기록도 확인했다. 따라서 계정 역할 또는 자원 gate의 전 계정 공통 차단은 재현되지 않았다.
- 실제 원인: 현재 NAS에 Python 코드 노트가 있는 두 계정의 최신 저장본을 운영 worker로 각각 실행했고 둘 다 exit 0이었다. 최근 버전 이력의 실패는 입력 중인 `P`/`PRI`/`pri` 같은 미완성 식별자, 빈 코드, 또는 Python 노트에서 JavaScript의 `console` 식별자를 실행해 발생한 `NameError`였다. 이는 서버·계정 장애가 아니라 해당 실행 시점 코드 오류다.
- UX 관찰: frontend는 상단에 공통 문구 `Python 코드가 오류와 함께 종료되었습니다.`를 먼저 표시하고 실제 `NameError` 원인은 아래 stderr 영역에 둔다. 따라서 사용자가 계정 공통 장애로 오해하기 쉽다. 현재는 850ms autosave가 끝난 중간 입력본도 실행할 수 있어 입력을 잠시 멈춘 상태의 미완성 코드가 버전과 실행 대상이 될 수 있다.
- 현재 기능 경계: 이 실행기는 Jupyter의 지속 kernel이 아니라 저장된 Python 코드 노트 전체를 매번 새 컨테이너에서 한 번 실행한다. 기본 이미지는 Python 표준 라이브러리 중심이며 `numpy`/`pandas` 같은 추가 패키지, 네트워크, NAS 파일 mount, 셀 간 변수 유지가 없다. 해당 기능을 기대한 코드는 별도 오류가 정상적으로 발생한다.
- 결론·다음 안전 조치: 공통 backend 수정 근거는 현재 없다. 다음 개선 후보는 실행 전에 syntax/미완성 입력을 구분해 안내하고, `NameError`·`ModuleNotFoundError`·timeout·자원 제한을 사용자 문장으로 분류하며, 성공/실패와 stderr를 같은 상단 결과에 표시하는 UI다. 실제 사용자가 본 정확한 오류 문구가 위 이력과 다르면 그 문구와 시각으로 API 응답을 추가 추적한다.

## 2026-09-07 Python 오류 분류 개선 및 JavaScript 격리 실행 추가

- 요청 요지: 정상인 NAS를 Python 오류로 오해하지 않도록 원인을 명확히 표시하고, 기존 Python과 같은 수준의 JavaScript 코드 실행을 Note Studio와 AI 에이전트에 추가한다.
- 구현: `managedJavaScriptWorker`를 추가해 `node:22-alpine`에서 저장된 JavaScript 코드 노트를 일회성으로 실행한다. Python과 동일하게 Docker network none, non-root UID, read-only rootfs, cap-drop ALL, no-new-privileges, CPU 0.5 core, RAM/swap 256MiB, PID 64, 15초, 코드 128KiB, 출력 64KiB 제한을 강제한다. 호스트 경로·NAS 파일·인증정보를 mount 또는 전달하지 않는다.
- API·UI: `POST /api/note-studio/notes/:noteId/javascript/run`을 추가하고 Python/JavaScript 라우트를 공통 실행 경로로 묶었다. Note Studio의 JavaScript 코드 페이지에도 실행 버튼과 결과 창이 나오며, 빈 정상 출력은 `출력 없음 · 정상 종료`로 구분한다. SyntaxError, NameError/ReferenceError, 모듈 없음, timeout, 출력 초과, worker 장애를 분류해 사용자 코드 문제를 서버 오프라인으로 표현하지 않는다. Python에서 `console.log`를 쓰거나 JavaScript에서 `print`를 쓴 경우 올바른 출력 함수를 안내한다.
- AI 연결: `run_javascript_note`를 101번째 strict 도구로 등록했다. JavaScript 실행도 compute 위험 등급이며 `auto_all`에서도 별도 승인을 기다린다. 승인 후에는 저장 revision이 정확히 일치하는 JavaScript 코드 노트만 실제 제품 API로 실행한다.
- 런타임 준비: NAS에 공식 `node:22-alpine` 이미지를 받아 실행 준비를 마쳤다. 이 변경은 Python 환경을 대체하지 않으며 두 런타임은 독립 컨테이너다.
- 검증: 로컬 신규/관련 23/23, backend 전체 102 pass·5 환경 조건부 skip·0 fail, frontend production build와 react-pdf 9.2.1/PDF.js API+Worker 4.8.69 gate가 통과했다. NAS root 운영 조건에서는 실제 Python `print(6*7)`과 JavaScript `console.log(6*7)`이 각각 `42`와 exit 0을 반환했다. NAS backend 전체 104 pass·3 조건부 skip·0 fail, production build/PDF.js gate가 통과했다. 일반 SSH 사용자의 최초 probe는 Docker socket 권한 때문에 실패했지만 PM2 제품 프로세스는 root이므로 운영 실행 권한과 일치한다.
- 기능 경계: 이번 JavaScript 실행은 브라우저 DOM이나 지속 REPL/Jupyter가 아닌 Node.js CommonJS 일회성 실행이다. 외부 npm 패키지 설치, 네트워크, NAS 파일 접근, 프로세스 유지, 실행 간 변수 보존은 허용하지 않는다.
- 배포·운영: 코드 커밋 `5e82b17`을 GitHub와 NAS 활성 브랜치에 fast-forward했다. `main.173251bf.js`를 `/var/www/html`에 배포했고 build와 운영 파일 SHA-256이 일치하며 공개 HTML도 같은 bundle을 참조한다. `ssh`, `tailscaled`, `nginx`, `docker`, `pm2-root`, `cloudflared`는 active, PM2 `msp-backend`는 online/save, 내부 3030과 공개 HTTPS는 200, 무인증 JavaScript 실행 API는 401이다.
- 남은 확인: 로그인된 실제 Note Studio에서 JavaScript 코드 페이지의 버튼·결과 창·오류 문구를 마우스로 확인하는 육안 E2E만 남았다. 자동·운영 검증에서 기능 장애는 발견되지 않았다.

## 2026-09-07 Python 기본 패키지 런타임과 외부 패키지 안전 설계

- 사용자 요청: Python 관련 기본 패키지를 준비해 사용자가 바로 쓸 수 있게 하고, 기본 목록에 없는 외부 패키지를 가져오는 방식도 설계한다.
- 기본 런타임: 기존 stdlib 중심 `python:3.12-alpine` 직접 실행을 `msp-python-runtime:2026.09.07-1`로 교체했다. base image digest를 고정하고 wheel 전용 설치와 `pip check`를 거친 데이터·수치·그래프·이미지·문서·HTTP 파싱·유틸리티 직접 패키지 25개를 포함한다. NumPy, Pandas, SciPy, SymPy, scikit-learn, statsmodels, Matplotlib, Seaborn, Plotly, Pillow, openpyxl, XlsxWriter, python-docx, pypdf, ReportLab, requests, HTTPX, Beautiful Soup, lxml, dateutil, pytz, PyYAML, tqdm, regex, SQLAlchemy가 대상이다. 정확한 버전은 `backend/python-runtime/requirements.lock`과 서버 카탈로그가 기준이다.
- UI·API·AI: 로그인 전용 `GET /api/note-studio/python/runtime`을 추가했다. Python 코드 페이지의 `패키지` 화면은 설치된 버전과 import 이름, 실행 중 network·pip 차단을 함께 표시한다. AI에는 읽기 전용 `get_python_runtime` 도구를 추가해 현재 지원 범위를 추측하지 않고 조회한다. 전체 AI 카탈로그는 13개 영역 102개 도구다.
- 자원·보안: 실제 패키지 import를 고려해 Python 실행 예약을 RAM 512MiB·CPU 25%, 컨테이너 한도를 CPU 0.75로 조정했다. 기존 non-root, network none, read-only rootfs, cap-drop, no-new-privileges, PID 64, 15초, 코드·출력 제한과 사용자별 resource admission은 유지한다. PyTorch·TensorFlow·CUDA·브라우저·대형 LLM은 낮은 사양 NAS의 기본 이미지에 넣지 않는다.
- 외부 패키지 설계 경계: 실행 컨테이너 안의 `pip install`과 인터넷은 열지 않는다. 향후 노트북별 요청은 정규 PyPI 이름과 정확 버전만 받고 URL·Git·local path·private index·pip option을 거절한다. 별도 builder가 wheel only 다운로드, 전이 의존성 lock, SHA-256, 취약점·금지 목록, 압축/용량/시간 검사를 통과한 lock-hash 불변 이미지만 원자 활성화한다. 실패하면 기존 revision을 유지하며 같은 lock hash는 공유 cache를 쓰되 ACL·사용자 quota·queue·회수 정책을 둔다. 이 self-service는 설계만 완료했고 안전 경계 전체가 구현될 때까지 UI/API에 노출하지 않는다.
- 실제 검증: 로컬 backend 111개 중 105 pass·6 환경 조건부 skip·0 fail, frontend production build와 PDF.js API/Worker 4.8.69가 통과했다. NAS의 512MiB·network none·read-only 실제 컨테이너에서 직접 패키지 25/25 import, NumPy/Pandas 계산, SymPy, Matplotlib PNG 생성과 `pip check`가 성공했다. 제품 worker 통합 5/5, NAS 전체 backend 111개 중 107 pass·4 skip·0 fail이다. 운영 image ID는 `c92c720cc0ed`, 크기는 851,302,000 bytes다.
- 배포: 코드 commit `654ac31`을 GitHub와 NAS 활성 브랜치에 clean fast-forward했다. 운영 bundle은 `main.7af33d11.js`이며 build와 `/var/www/html`이 일치한다. `ssh`, `tailscaled`, `nginx`, `docker`, `pm2-root`, `cloudflared` active, PM2 `msp-backend` online/save, 내부 3030·공개 HTTPS 200, 무인증 runtime API 401이다.
- 기록·남은 확인: `docs/NAS_PROJECT_LOG.xlsx`, `docs/programs/NAS_NOTE_STUDIO_SPEC.xlsx`, `docs/PYTHON_PACKAGE_RUNTIME_DESIGN.md`에 구현·공급망 경계·시험·보류 상태를 남겼다. 로그인된 Note Studio에서 패키지 dialog를 누르는 육안 E2E와 외부 패키지 self-service 구현은 남아 있다.

## 2026-09-07 블록 노트 Tab 들여쓰기

- 사용자 요청: Note Studio의 블록 노트 본문에서 Tab을 눌렀을 때 웹 상단바나 다른 버튼으로 초점이 이동하지 않고 현재 내용이 들여쓰기되어야 한다.
- 원인: 기존 `handleKeyDown`은 `1.`, `-`, `[ ]`, 제목, 인용, 코드, 구분선 같은 특정 마커 뒤의 Tab만 처리했다. 일반 문장, 제목, 코드 블록, 목록과 Shift+Tab은 브라우저 기본 포커스 이동으로 빠졌다.
- 구현: Tiptap의 paragraph, heading, codeBlock에 영속 `indentLevel` 속성을 추가했다. 본문 안의 모든 Tab은 기본 동작을 차단한다. 일반 블록은 1.5rem씩 최대 8단계 들여쓰고 Shift+Tab은 한 단계 내어쓴다. ordered/bullet/task list는 단순 여백 대신 `sinkListItem`/`liftListItem`으로 실제 목록 구조를 중첩·해제한다.
- 호환성: 기존 마커+Tab 변환을 가장 먼저 처리해 `1.` 자동 번호 목록, `-` 목록, `[ ]` 할 일, 제목·인용·코드·구분선 단축키를 유지한다. 편집기 밖의 Tab 키는 접근성용 브라우저 포커스 이동을 그대로 사용한다. `indentLevel`은 노트 JSON에 저장되므로 기존 autosave와 재접속 복원의 대상이다.
- 검증·배포: 로컬과 NAS에서 Note command focused Jest 6/6, production build, react-pdf 9.2.1/PDF.js API+Worker 4.8.69 검사가 통과했다. 코드 커밋 `e64643d`를 GitHub와 NAS 활성 브랜치에 fast-forward했고 운영 build와 `/var/www/html`이 모두 `main.490657bd.js`다. 내부 3030과 공개 HTTPS는 200, nginx·docker·tailscaled·cloudflared는 active, PM2 `msp-backend`는 online이다.
- 기록·검증 경계: 마스터 로그와 Note Studio 전용 명세의 단축키, 데이터 모델, 시험, 구현 상태를 갱신하고 artifact-tool 재열기·수식 오류·문자 깨짐·렌더를 확인했다. 로그인 세션 없는 자동 검증에서는 실제 노트 caret의 육안 E2E를 수행하지 않았지만 키 처리, 저장 속성, 빌드와 운영 반영은 검증했다.

## 2026-09-07 AI 에이전트 채팅 메시지 복사

- 사용자 요청: AI 에이전트 채팅의 사용자·AI 메시지가 복사되지 않는 문제를 해결한다.
- 원인: `AiAgentPanel`의 메시지는 단순 텍스트 렌더링만 있었고 전체 메시지 복사 버튼이 없었다. `navigator.clipboard`가 보안 컨텍스트·브라우저 정책·권한 때문에 거절되는 환경을 위한 대체 경로도 없었다.
- 구현: 모든 사용자·AI 말풍선에 `메시지 복사` 버튼을 추가하고 본문에 `user-select: text`를 명시해 마우스 선택과 Ctrl+C를 허용했다. 버튼은 Clipboard API를 먼저 사용하고 실패하면 화면 밖 readonly textarea를 선택해 `execCommand('copy')`를 시도한다. 임시 요소는 성공·실패와 관계없이 `finally`에서 제거한다. 성공하면 버튼 안내가 `복사됨`으로 바뀌고 두 경로가 모두 실패하면 직접 선택·Ctrl+C 안내를 표시한다.
- 데이터 경계: 복사 대상은 화면에 표시된 메시지 문자열뿐이다. action 객체, 파일 내용, 인증정보, tool metadata를 추가로 포함하지 않는다.
- 검증·배포: 현대 Clipboard API 성공, 권한 거절 뒤 fallback, 복사 수단 없음의 3개 회귀와 기존 Note 단축키를 합쳐 로컬·NAS focused Jest 9/9가 통과했다. 양쪽 production build와 react-pdf 9.2.1/PDF.js API+Worker 4.8.69 gate도 통과했다. 코드 커밋 `3a50ecc`를 GitHub와 NAS 활성 브랜치에 fast-forward했고 운영 build와 `/var/www/html`은 `main.81e0fc06.js`로 일치한다. 내부 3030·공개 HTTPS는 200, nginx·docker·tailscaled·cloudflared는 active, PM2 `msp-backend`는 online이다.
- 검증 경계: 로그인 세션 없는 자동 브라우저에서는 OS 클립보드 내용을 육안 확인하지 못했다. 브라우저 API 두 경로와 DOM 정리, production compile, 운영 번들 반영은 자동 검증했다.

## 2026-09-07 Note Studio Notion형 블록 우클릭 메뉴

- 사용자 요청: 블록 노트 편집 바탕 우클릭 메뉴가 Office 파일 생성·연결뿐인 상태를 고치고, Notion의 실제 블록 UI와 편의 기능을 조사해 NAS 구조에 맞게 폭넓게 구현한다.
- 조사 결과: 공식 Notion 문서의 블록 메뉴는 유형 변경, 색, 블록 링크, 복제, 이동, 삭제, 댓글·제안·AI와 단어·문자 수를 현재 블록에 적용한다. Tiptap은 메뉴 UI와 editor command/transaction을 분리하는 방식을 제공한다. 조사와 적용 경계는 `docs/NOTE_STUDIO_NOTION_CONTEXT_MENU_AUDIT.md`에 정리했다.
- 원인: 기존 `NoteStudio.js`의 편집기 전체 `onContextMenu`가 좌표의 블록을 식별하지 않고 `officeMenu` 하나만 열었다. 따라서 문서 연결 요구는 처리했지만 블록 편집의 기본 작업 모델이 없었다.
- 구현: 우클릭 좌표의 selection을 먼저 고정하고 main/insert/transform/color/document 5단 메뉴를 연다. 본문·H1~H3·불릿·번호·할 일·인용·코드 변환, 글자색·배경색, 단일 블록 복제·형제 위/아래 이동, 일반 블록 indent와 목록 sink/lift, 블록 텍스트 복사·잘라내기, 삭제, 단어·문자 수를 제공한다. 삽입에서는 기존 slash registry, 하위 페이지, NAS 첨부, DOCX/XLSX/PPTX/HWPX 생성·다른 NAS 위치 흐름을 재사용한다.
- 안전·AI: 잘라내기는 클립보드 복사 성공 후에만 삭제한다. 마지막 블록 삭제는 빈 문단을 유지한다. 색은 허용된 이름만 JSON/DOM 속성으로 저장한다. `AI에게 이 블록 요청`은 현재 noteId/notebookId와 최대 4,000자 텍스트를 AI 패널 입력 초안으로 채울 뿐 자동 전송·실행하지 않아 API 비용을 발생시키지 않는다. Shift+우클릭은 브라우저 기본 메뉴를 유지한다.
- 검증·배포: 새 helper, 기존 Note command와 clipboard focused Jest가 로컬·NAS에서 11/11 통과했고 양쪽 production build와 react-pdf 9.2.1/PDF.js API+Worker 4.8.69 gate가 통과했다. 운영 build와 `/var/www/html`은 `main.17763957.js` SHA-256이 일치한다. 내부 3030·공개 HTTPS 200, `ssh`·`tailscaled`·`nginx`·`docker`·`pm2-root`·`cloudflared` active, PM2 `msp-backend` online이다.
- 기록: 마스터 `NAS_PROJECT_LOG.xlsx`와 Note Studio 전용 명세의 feature, relation, code, context menu, source, test, change/status, request/patch 기록을 갱신했다. artifact-tool로 재열기·수식 오류 0건·변경 시트 렌더를 확인했다. 기존 문서의 `??` 문자열은 인코딩 방지 규칙과 과거 장애 원문이며 새 깨짐이 아니다.
- 남은 제품 경계: 블록 링크·댓글·제안·다른 페이지 이동·다중 선택 drag·synced block은 현재 JSON에 영구 blockId가 없어 위치 기반으로 흉내 내면 편집 뒤 잘못된 블록을 가리킨다. `PENDING-NOTE-STUDIO-BLOCK-COLLAB-20260907`로 분리했으며 stable blockId migration, 권한, revision/Yjs anchor, 원자 undo를 함께 구현한 뒤 노출한다.
- 배포 상태: 코드 커밋 `02d21db`를 GitHub와 NAS 활성 브랜치에 fast-forward하고 운영 정적 경로까지 배포했다. 문서 상태 정정 커밋은 같은 브랜치에 후속 반영한다. 로그인된 실제 Note Studio에서 문단·목록·마지막 블록·한글 IME·포인터 메뉴를 육안 확인하는 최종 E2E만 남는다.

## 2026-09-08 계정·노트북 경계형 터미널과 접이식 탐색기

- 사용자 요청: Note Studio에 터미널을 추가하되 로그인한 사용자와 선택한 노트북 경로에서 열고, 노트북별로 하위 페이지를 숨길 수 있게 하며, 터미널 옆에서 실제 하위 파일 목록을 함께 보도록 한다. 관련 제품의 배치·보안·편의 기능도 공식 문서와 비교한다.
- 조사·결정: JupyterLab의 파일 탐색기+주 작업 영역과 저장되는 레이아웃을 참고하되, xterm.js가 경고하는 강력한 터미널 권한·신뢰 불가 데이터·WebSocket 경계 때문에 첫 단계는 호스트 PTY가 아닌 요청별 격리 명령 터미널로 구현했다. Docker의 기본 무제한 상태를 사용하지 않고 자원 제한을 명시했다.
- 구현: 선택 노트북 헤더 더블클릭·도구 버튼·페이지 헤더 버튼으로 터미널을 연다. 왼쪽에는 실제 폴더/파일 목록, 오른쪽에는 출력·명령 입력을 배치하고 파일 목록 폭은 별도 토글로 숨긴다. 노트북 트리는 각 노트북마다 하위 페이지 접기/펼치기와 전체 접기를 제공하며 이 상태, 마지막 터미널 노트북, 터미널·파일 목록 열림 상태를 계정 view-state로 복원한다. 표시 경로는 내부 물리 경로를 노출하지 않는 `/<로그인ID>/NOTE MANAGER/<노트북>` 별칭이다. 명령 기록 Up/Down, Ctrl+L, clear, cd, pwd, 실행 후 파일 목록 갱신을 지원한다.
- 보안: 서버가 현재 로그인 계정의 개인 NOTE MANAGER registry에서 notebookId를 다시 조회하고 realpath로 경계를 검증한다. 선택 노트북 하나만 read-write mount하며 symlink는 탐색기에서 제외한다. 컨테이너는 network none, non-root, read-only rootfs, cap-drop ALL, no-new-privileges, CPU 0.5, RAM/swap 256MiB, PID 64, 20초, 명령 16KiB, 출력 128KiB 제한과 기존 사용자별 resource reservation을 적용한다. 호스트 경로·다른 계정·Docker socket·인증정보는 전달하지 않는다.
- 로컬 검증: 터미널 경로·Docker argument·노트북 계정 격리 focused 22/22, backend 전체 115개 중 108 pass·7 환경 조건부 skip·0 fail, production build와 react-pdf 9.2.1/PDF.js API+Worker 4.8.69 gate, Node syntax, `git diff --check`가 통과했다. 실제 Docker 실행·운영 배포·로그인 화면 E2E 결과는 후속 배포 확인 뒤 이 항목에 덧붙인다.
- 의도적 1차 경계: 현재는 명령마다 새 컨테이너를 여는 one-shot shell이다. 지속 PTY, vim/top 같은 대화형 TUI, shell Tab 자동완성, 장시간 프로세스, 네트워크·패키지 설치는 아직 제공하지 않는다. 이를 열려면 인증된 WebSocket의 origin/session 재검증, resize/interrupt, idle cleanup, 감사·quota·동시성 정책을 별도 완성해야 한다.
- 실제 NAS 발견·교정: 운영 NOTE MANAGER가 root:root 0700이므로 단순히 non-root 컨테이너로 낮추면 쓰기가 거부됐다. 컨테이너를 root로 올리지 않고, 실행 전 서버가 선택된 노트북 하나에만 전용 numeric UID 65532의 재귀 ACL을 부여하도록 수정했다. 계정 상위 폴더는 root 0700이고 다른 경로는 mount하지 않으므로 호스트·타계정 접근은 열리지 않는다.
- 운영 검증·배포: commits `34d616f`, `65cf9a9`를 GitHub와 NAS 활성 브랜치에 fast-forward했다. NAS 전체 backend 115개 중 110 pass·5 환경 skip·0 fail, 수정 후 focused 22/22와 root 운영 조건의 실제 Python·JavaScript·노트북 터미널 3/3이 통과했다. 터미널은 `/workspace/src`에 실제 파일을 만들고 읽었으며 `--network none` 연결 실패를 확인했다. production build/PDF.js API+Worker 4.8.69를 통과한 `main.318445b3.js`를 `/var/www/html`에 배포했다. `ssh`, `tailscaled`, `nginx`, `docker`, `pm2-root`, `cloudflared` active, PM2 `msp-backend` online/save, 내부 3030·공개 HTTPS 200, 무인증 files/terminal API 401, NAS checkout clean이다.
- 화면 검증 경계: 새 운영 bundle이 제공되는 공개 로그인 화면은 Chrome에서 직접 확인했다. 자동 브라우저에 인증된 NAS 세션이 없어서 실제 사용자 노트북 이름·파일을 열거나 자격정보를 재사용하지 않았으며, 노트북별 접기·옆 파일 목록 토글·명령 입력의 최종 육안 E2E는 로그인된 세션에서 한 번 확인해야 한다. 이는 구현·컨테이너·API·배포 검증과 분리해 기록한다.

## 2026-09-08 Note Studio 전체 사이드바·노트/프로젝트 구분·대화형 실행 콘솔

- 사용자 교정: “접기”는 각 노트북의 하위 목록만 접는 기능이 아니라 Note Studio의 왼쪽 목록 영역 전체를 사이드바처럼 숨기고 다시 여는 기능이다. 코드 실행은 결과 dialog가 아니라 편집기 하단의 숨길 수 있는 콘솔을 열고, 실행 중인 프로그램에 `input()`·Node `readline`과 같은 표준 입력을 전송해야 한다. 노트북은 Notion식 문서 중심 `노트`와 코드·파일·실행 중심 `프로젝트`를 생성 시 구분한다.
- UI 구현: 전체 왼쪽 사이드바를 헤더 버튼 또는 `Ctrl+B`로 접고, 접힌 동안 42px 복원 rail을 남긴다. 상태는 계정·장치별 Note Studio view-state에 저장한다. 실행 버튼은 기존 결과 dialog를 제거하고 하단 `실행 콘솔`을 연다. 콘솔은 stdout/stderr/system/input을 구분해 누적하고 자동 스크롤, stdin 입력, 중지, 기본/확대 높이, 숨기기와 재열기를 지원한다. 숨겨도 실행은 중단되지 않는다.
- 작업공간 모델: notebook registry에 `kind=notes|project`를 추가했다. 기존 kind 없는 노트북은 데이터 이동 없이 `notes`로 읽는다. 노트는 블록·Markdown·TXT 문서 흐름을 우선하고, 프로젝트는 실제 폴더·코드·터미널·실행 흐름을 우선한다. 둘 다 기존 NOTE MANAGER 물리 폴더와 페이지 계층을 공유하므로 별도 저장소나 계정 경계를 만들지 않는다. AI의 `create_notebook`도 kind를 명시해야 한다.
- 대화형 실행: 새 세션 manager와 4개 REST endpoint가 서버 저장본 revision·language·notebookId를 재검증하고, 선택한 물리 노트북 폴더 하나만 `/workspace`에 read-write mount한다. Docker stdin을 연 상태로 유지해 실행 중 입력을 전달하며 상태·증분 이벤트 cursor·중지·10분 결과 보존을 제공한다. 세션은 서버 인증에서 얻은 owner key에 묶여 다른 계정이 ID를 알아도 404로 거부한다.
- 자원·보안: 기존 resource admission을 세션이 끝날 때까지 점유하고 Python 512MiB/0.75 CPU, JavaScript 256MiB/0.5 CPU, PID 64, 최대 120초, 입력 합계 64KiB, 출력 256KiB를 제한한다. network none, non-root UID 65532, read-only rootfs, cap-drop ALL, no-new-privileges, 선택 노트북 ACL만 유지한다. 호스트 셸·다른 계정·Docker socket·인증정보는 전달하지 않는다. 일시적인 polling 오류는 프로그램 실패로 오판하지 않고 제한된 backoff로 자동 재연결한다.
- 검증: 로컬 backend 전체 119개 중 111 pass·8 환경 skip·0 fail, focused 35/35와 production/PDF.js 4.8.69 build가 통과했다. NAS 전체는 119개 중 113 pass·6 환경 skip·0 fail이다. root 운영 Docker 통합에서 Python/JavaScript one-shot, 노트북 write/network 경계와 새 Python stdin 세션·타 owner 차단 4/4가 통과했다. 프런트 실행 콘솔·명령 테스트 8/8와 production/PDF.js build가 통과했다.
- 배포: 기능 commits `990aca8`, `043358a`를 GitHub와 NAS 활성 브랜치에 fast-forward했다. 운영 build와 `/var/www/html`은 `main.98fb0725.js` SHA-256이 일치한다. `ssh`, `tailscaled`, `nginx`, `docker`, `pm2-root`, `cloudflared` active, PM2 `msp-backend` online/save, 내부 3030·공개 HTTPS 200, 무인증 세션 생성 API 401이다.
- 현재 경계: 대화형 실행은 현재 준비된 Python과 JavaScript에만 제공한다. `scanf`가 필요한 C/C++ compiler/runtime은 아직 등록하지 않았으므로 C 입력 프로그램을 지원한다고 표시하지 않는다. 지속 PTY/TUI는 기존 노트북 터미널의 별도 후속 범위다. 자동 브라우저에 로그인된 NAS 세션이 없어 실제 사용자 데이터로 사이드바·하단 콘솔의 최종 육안 E2E는 수행하지 않았으며, 코어 UI unit·실제 Docker stdin·운영 bundle까지는 확인했다.

### 2026-09-08 하단 실행 콘솔 높이 교정

- 사용자 교정: 하단 터미널이 편집기를 다 가려서는 안 된다. 원인은 기본 `32vh/330px`, 확대 `58vh/560px` 상한이 작은 Note Studio 창에서 지나치게 컸기 때문이다.
- 수정: 기본 콘솔은 작업영역 24%·최대 220px, 확대도 42%·최대 420px으로 제한했다. 편집기 영역은 최소 58%를 유지한다. 콘솔 숨김·재열기, stdin, 실행 중지와 자동 재연결 동작은 그대로 유지한다.
- 검증·배포: commit `ca6ee58`을 GitHub와 NAS 활성 브랜치에 fast-forward했다. NAS frontend 8/8, production build와 PDF.js 4.8.69 gate가 통과했다. build와 `/var/www/html`은 `main.0b20a64b.js` SHA-256이 일치하고 내부·공개 HTTP 200, PM2 `msp-backend` online이다. 로그인된 실제 작은 창의 체감 높이 육안 확인만 남는다.

### 2026-09-08 VS Code형 단일 하단 도킹 터미널 교정

- 사용자 교정: 단순히 터미널 높이를 줄이는 것이 아니라 VS Code처럼 노트·코드 편집기는 위에 계속 보이고 터미널은 같은 창의 맨 아래에만 도킹되어야 한다.
- 실제 원인: `terminalOpen` 조건이 참이면 메인 편집기 전체를 `NoteStudioTerminal`로 교체하는 삼항 렌더링 구조였다. 코드 실행 콘솔만 편집기 아래 형제였기 때문에 일반 터미널과 실행 콘솔의 배치 규칙도 서로 달랐다.
- 구현: 메인 편집기/프로젝트 안내 렌더링과 하단 패널 렌더링을 완전히 분리했다. 일반 터미널은 180~320px, 작업영역 최대 42%의 하단 dock으로 표시한다. 일반 터미널과 코드 실행 콘솔은 같은 하단 자리에서 하나만 보이며, 코드 실행은 일반 터미널을 닫고 실행 콘솔을 우선하고 터미널 열기는 실행 콘솔을 숨긴다. 숨겨진 실행 콘솔 재열기 버튼도 터미널을 닫고 즉시 실행 결과를 표시한다.
- 보존된 동작: 좌측 노트북/페이지 sidebar, 위 편집기, 터미널 파일 탐색기, stdin, 중지, 숨김·재열기, 실행 세션 소유자·노트북 경계와 자원 제한은 그대로 유지한다. 터미널을 닫아야만 편집기로 돌아가는 이전 전체 화면 전환은 제거했다.
- 검증·배포: 코드 commit `406f8c8`을 GitHub와 NAS 활성 브랜치에 fast-forward했다. 로컬 production build와 PDF.js 4.8.69 gate, NAS frontend focused 8/8와 production/PDF.js build가 통과했다. 운영 `/var/www/html`은 `main.0de8ab2d.js`를 제공하고 내부 3030·공개 HTTPS는 200이다.
- 검증 경계: 자동 브라우저에 로그인된 NAS 세션이 없어 실제 사용자 노트에서 편집기 위·터미널 아래 배치를 육안으로 누르는 E2E만 남는다. 코드 구조·빌드·관련 회귀·운영 반영은 완료했다.

### 2026-09-08 Note Studio 상단 공간 압축·긴 버튼 한 줄 교정

- 사용자 요청: Note Studio의 중복 상단바를 없애고 노트 제목 입력 줄을 얇게 만들어 편집 영역을 최대화한다. `Python 실행`처럼 긴 버튼이 두 줄로 깨지는 현상과 다른 UI의 동일 위험도 함께 검사한다.
- 원인: 앱 창의 46px 이름 header, 왼쪽 sidebar의 Note Studio 이름·설명 header, 선택 페이지의 55px 제목/도구줄이 겹쳐 있었다. MUI Button의 공통 테마에는 줄바꿈 방지 규칙이 없고 좁은 도구줄에 언어명과 동작명을 함께 넣어 버튼 높이가 늘어날 수 있었다.
- 구현: inline으로 연 Note Studio의 앱 이름 header는 제거했다. 별도 창은 이동·최소화·최대화·닫기를 잃지 않도록 이름만 숨긴 30px compact chrome으로 줄였다. sidebar 이름·설명은 제거하고 38px 아이콘 도구줄만 남겼으며 페이지 제목/도구줄은 40px로 고정했다. 제목 입력이 남은 폭을 우선 사용하고 도구줄은 한 줄 가로 overflow로 처리한다.
- 라벨 교정: 언어 선택에 이미 Python/JavaScript가 표시되므로 실행 버튼은 `실행`, 연결 문서는 `문서`, import는 `파일 가져오기`, 터미널 탐색기는 `파일관리자에서 열기`로 줄였다. AI의 긴 재개 동작은 `답변 이어가기`, PC 연결 dialog는 `Drive 열기/설치 앱 연결/다운로드/탐색기 열기`, 문서 변환 완료 도구는 `결과 폴더`로 축약했다. 전체 의미는 tooltip과 aria-label에 유지한다. 저장 상태도 `대기/저장 중/충돌/실패`로 줄였고 모든 NAS MUI Button에 `white-space: nowrap`과 `flex-shrink: 0`을 적용해 다른 프로그램의 버튼도 두 줄로 갈라지지 않게 했다.
- 회귀: `frontend/scripts/verify-note-studio-compact-layout.mjs`가 중복 제목 제거, 30/40px 높이, 짧은 실행·문서 라벨, Note Studio/전역 한 줄 규칙을 검사한다. 로컬 verifier와 production/PDF.js 4.8.69 build가 통과했고 NAS에서도 verifier와 기존 frontend 8/8이 통과했다.
- NAS 빌드 관찰: NAS 직접 production build는 swap 976MiB가 전부 사용된 상태에서 조기 종료됐고 당시 load average가 42까지 상승했다. 소스·테스트 오류는 아니며 최종 commit과 동일한 검증된 Windows 로컬 build `main.48759c30.js`를 staging 경로로 전송해 `/var/www/html`에 배포했다. 내부 3030과 공개 HTTPS는 200이다. 저사양 NAS에서 production build를 연속 실행하지 않는다.
- 현재 경계: 자동 브라우저의 NAS 탭은 로그인 화면이라 실제 사용자 Note Studio의 좁은 창, 매우 긴 노트명, hover tooltip을 육안 확인하지 못했다. 정적 정책·production compile·NAS 회귀·운영 번들 반영은 완료했고 다음 로그인 세션에서는 창 폭을 줄여 한 줄 유지와 제목 입력 폭을 최종 확인한다.

### 2026-09-08 전체 플랫폼 UI 컨트롤 계약·취약 영역 교정

- 사용자 요청: Note Studio에서 발견한 두 줄 버튼 문제만 고치는 데 그치지 말고 전체 플랫폼의 다른 화면도 전수 확인한다. 앞으로 추가하는 버튼과 기능에도 같은 UI 주의사항이 자동으로 적용되고 회귀 검증되어야 한다.
- 전수 진단: `frontend/src`의 115개 JavaScript/TypeScript source를 대상으로 버튼·탭·Chip·DialogActions·가로 툴바·창 title·파일/폴더/사용자/앱 동적 이름을 검색했다. 실제 공통 결함은 Button nowrap만으로 부모 행의 overflow를 해결하지 못하는 점, 탭과 DialogActions의 좁은 화면 정책 부재, 동적 Chip/창 이름이 제어 버튼을 밀 수 있는 점, 문서 변환의 고정 가로 버튼 그룹이었다.
- 전역 계약: `ThemeContext`에서 Button 한 줄·비축소를 유지하고 DialogActions는 버튼 단위 wrap과 일정 gap을 사용한다. Tabs는 작은 화면에서 가로 스크롤 버튼을 제공하고 Chip label은 정해진 폭에서 말줄임표를 사용한다. `.nas-control-row`와 `.nas-dynamic-label`을 추가해 새 기능도 컨트롤 단위 재배치와 `min-width:0 + ellipsis` 규칙을 재사용한다. 설명 본문이나 사용자가 쓴 문장까지 전역으로 자르지는 않는다.
- 실제 교정: `TopBar`, `GlobalAppWindowLayer`, 구·신 NAS 창 구현, 기본 `Header`, `DocumentStudio`를 수정했다. 긴 최소화 파일·폴더·앱·채팅 이름과 창 title에는 전체 title을 남기고, 창 제어 그룹은 줄어들지 않게 했다. 모바일 top bar에서는 최소화 Chip을 숨기고 기존 웹 창 전환 기능으로 접근한다. Document Studio의 기기/NAS 불러오기 버튼은 작은 화면에서 세로 배치하고, 순서/진행 버튼은 컨트롤 단위로 wrap하며 긴 picker 경로와 항목 이름을 안전하게 자른다. 주요 IconButton에는 aria-label/title을 보강했다.
- 향후 필수 규칙: 버튼 텍스트를 두 줄로 접어 공간 문제를 숨기지 않는다. 짧은 라벨+tooltip/aria-label을 우선하고, 의미를 줄일 수 없으면 부모 action group을 wrap 또는 세로 배치한다. 동적 compact 이름은 `minWidth:0`, ellipsis, 전체 title을 함께 사용하고 창 닫기·최대화 같은 제어 그룹은 `flexShrink:0`을 유지한다. 작은 화면에서 기능을 숨길 때는 창 전환기 같은 대체 접근 경로가 반드시 있어야 한다.
- 자동 검증: `frontend/scripts/verify-ui-contract.mjs`와 `verify:ui-contract`를 추가했다. 실행 위치와 무관하게 frontend root를 찾으며 Button, DialogActions, Tabs, Chip, 동적 이름과 주요 창 title 계약이 제거되면 실패한다. UI contract, window manager, Note Studio compact verifier가 통과했고 production build 및 react-pdf 9.2.1/PDF.js API+Worker 4.8.69 gate가 통과했다. 로컬 중복 ESLint 설치 경로 충돌은 `DISABLE_ESLINT_PLUGIN=true`로 compile을 별도 확인했으며 소스 컴파일 오류는 없었다.
- 배포: 코드 commits `a9c4b8c`, `5a80b8e`를 GitHub와 NAS 활성 브랜치에 fast-forward했다. 검증된 로컬 산출물 `main.29ae622b.js`를 `/var/www/html`에 배포했고 내부 3030과 공개 HTTPS는 모두 200이다. 마스터 workbook의 feature/relation/code/do-not-break/patch/request/check 기록을 artifact-tool로 갱신하고 수식 오류·문자 깨짐 검사와 변경 시트 렌더를 확인했다.
- 남은 확인: 자동 브라우저에는 로그인된 NAS 세션이 없어 실제 사용자 데이터의 매우 긴 파일명·사용자명·노트명과 360px 폭에서 hover/title을 육안으로 누르는 E2E는 수행하지 않았다. 코드 계약·production build·NAS verifier·운영 번들 반영은 완료했으며, 다음 인증된 화면 확인에서는 이 시각 검증만 남는다.

### 2026-09-08 Note Studio 상단 버튼 작업 흐름별 재정렬

- 사용자 요청: 기능을 계속 나열해 난잡해진 Note Studio 상단바 버튼을 역할과 사용 순서에 맞게 제대로 정렬한다.
- 원인: 제목·저장 상태·언어·실행·콘솔·패키지·터미널·문서·버전·내보내기·첨부·삭제가 모두 같은 시각적 수준으로 한 줄에 있었다. 자주 쓰는 작업과 보조/위험 작업의 구분이 없고 작은 창에서는 핵심 동작까지 밀렸다. sidebar 상단도 목록 제어와 생성 동작이 구분되지 않았다.
- 페이지 상단 구조: `제목 + 저장 상태` → `코드 언어·실행·콘솔·패키지` → `노트북 터미널·문서 생성·첨부` → `더보기` 순서로 배치하고 그룹 사이에 세로 구분선을 넣었다. 일반 노트에는 코드 그룹을 표시하지 않는다. 40px 높이와 한 줄 가로 overflow는 유지한다.
- 더보기 메뉴: 버전 기록, 파일 내보내기, 휴지통 이동을 상단의 개별 아이콘에서 제거하고 아이콘+텍스트 메뉴로 묶었다. 휴지통 페이지에서는 같은 위치에 복원과 영구 삭제만 표시한다. 메뉴 버튼에는 `aria-haspopup`, `aria-expanded`, accessible label을 넣었고 삭제 색상과 기존 영구 삭제 확인은 유지한다.
- sidebar 상단: 왼쪽에는 목록 숨기기·모두 접기, 오른쪽에는 터미널·새 노트북·새 페이지를 두고 생성 그룹 앞에 구분선을 넣었다. 누락되어 있던 아이콘 버튼의 접근성 이름도 보강했다.
- 검증·배포: compact layout verifier에 더보기 메뉴와 sidebar 그룹 회귀를 추가했다. 로컬 compact/UI contract 검사와 production/PDF.js build가 통과했고, 로컬 window-manager verifier는 기존 node_modules의 Babel preset 누락 때문에 실행되지 않았으나 NAS의 정상 의존성에서는 compact/UI contract/window manager 검사가 모두 통과했다. 코드 commit `6c60603`을 GitHub와 NAS에 fast-forward하고 `main.5fd6891d.js`를 운영 배포했다. 내부 3030과 공개 HTTPS는 200이다.
- 기록·남은 확인: 마스터 workbook과 Note Studio 전용 명세에 UI 배치, 접근성, 회귀, 금지 규칙을 기록하고 artifact-tool 수식·문자 깨짐 검사와 렌더를 통과했다. 자동 브라우저에 로그인 세션이 없어 실제 일반/코드/휴지통 페이지에서 메뉴 포인터·키보드와 좁은 창을 누르는 육안 E2E만 남는다.

### 2026-09-08 Note Studio 전체 등록 언어·실행 대기열

- 사용자 요청: 현재 편집기에 등록된 언어를 자동 감지하고 자동완성·편집 기능과 실제 동작을 연결한다. 여러 사용자가 동시에 또는 연달아 실행하면 실시간 서버 자원과 사용자 제한을 계산해 안전한 요청은 즉시 실행하고 나머지는 순서대로 대기시킨다.
- 정확한 동작 구분: `plaintext`는 편집 전용, Python·JavaScript·TypeScript·Shell·SQL은 실행, JSON·YAML은 문법 검증과 정리 출력, HTML·CSS·Markdown은 미리보기다. 모든 항목을 컴파일이라고 부르지 않는다. Monaco 언어 서비스가 구문 강조·기본 완성을 제공하고 import는 확장자 우선, 새 plaintext 코드는 shebang·보수적 내용 힌트로 자동 감지하며 사용자의 수동 선택을 덮지 않는다.
- 격리 실행: 기존 Python/JavaScript 세션 manager에 TypeScript(Node 22 type stripping), Shell, 메모리 SQLite, 신뢰된 JSON/YAML validator를 추가했다. network none, non-root UID 65532, read-only rootfs, cap-drop ALL, no-new-privileges, CPU/RAM/PID/120초/입출력 제한과 현재 계정의 선택 노트북 하나만 read-write mount하는 경계는 동일하다. HTML/CSS는 sandbox iframe과 `default-src 'none'` CSP, Markdown은 raw HTML을 실행하지 않는 GFM renderer로 서버 실행과 분리했다.
- 실제 queue: resourceControl의 `queued`를 429로 폐기하던 경로를 owner-bound 실행 작업으로 바꿨다. 사용자 교대 우선 FIFO로 한 사용자의 burst가 다른 사용자를 계속 밀지 않게 하며 순번·이유·시작 전환을 하단 콘솔에 표시하고 대기 취소를 지원한다. 기존 실행 때문에 생긴 사용자 동시성/합산 한도는 대기하고, 요청 하나 자체가 정책을 넘거나 서버 hard gate에 걸리면 차단한다. 종료·실패·취소에서 예약을 회수하고 작업 메타는 10분 뒤 정리한다.
- 발견·교정: NAS Docker smoke에서 한 줄에 여러 SQL 문장이 있으면 Python sqlite API가 한 번에 한 문장만 허용해 실패했다. trusted runner가 문자 단위 `sqlite3.complete_statement`로 문장 경계를 분리하도록 고쳐 create/insert/select 연속 실행을 통과했다.
- 검증·배포: 코드 commits `7f321a3`, `d34d683`, verifier `349c7d9`를 GitHub와 NAS 활성 브랜치에 fast-forward했다. 로컬 focused backend 12/12와 production/PDF.js 4.8.69 build를 통과했다. NAS 전체 backend는 122개 중 116 pass·6 환경 skip·0 fail, 실행 콘솔 2/2, UI contract와 compact verifier, 실제 Docker Python/JavaScript/TypeScript/Shell/JSON/YAML/SQL 7/7을 통과했다. 운영 `main.140f9a32.js`는 로컬 build와 SHA-256이 일치하고 내부 3030·공개 HTTPS 200, 무인증 language/queue API 401, 필수 서비스 active, PM2 `msp-backend` online/save다.
- 기록·남은 경계: `NAS_PROJECT_LOG.xlsx`와 `NAS_NOTE_STUDIO_SPEC.xlsx`에 기능·관계·코드·API·보안·상태기계·성능·테스트·변경 상태를 갱신했다. artifact-tool로 사전/사후 렌더, 재열기와 수식 오류 검사를 완료했다. 로그인된 실제 화면에서 자동 감지·HTML/CSS/Markdown 미리보기와 두 계정 동시 queue 순번/취소를 누르는 최종 E2E는 인증 세션에서 남는다. 현재 TypeScript는 단일 파일의 erasable syntax 범위이며 TSX/JSX 다중 파일 bundling, C/C++/Java compiler, 서버 재시작 뒤에도 남는 durable multi-worker build queue는 별도 단계다.

### 2026-09-08 VS Code Explorer 조사 기반 노트북 메뉴·개발 도구

- 사용자 요청과 교정: 구현부터 시작하지 말고 VS Code에서 노트북/파일 트리 우클릭 메뉴와 확장 검색이 실제로 어떻게 배치되고 동작하는지 정확히 조사한 뒤 NAS 프로젝트에 맞게 구현한다.
- 조사 결과: VS Code Explorer는 고정 메뉴가 아니라 대상의 `contextValue`, 선택 상태, 파일/폴더 여부와 권한을 `when` 조건으로 평가해 명령을 노출한다. 중요한 인라인 동작은 최대 3개로 제한하고 나머지는 우클릭과 submenu에 둔다. 확장은 UI·workspace·web Extension Host에서 실행되며 Monaco 편집기만으로 임의 VSIX를 실행할 수 없다. 관련 공식 근거와 실제 Explorer 명령 그룹은 `docs/NOTE_STUDIO_VSCODE_EXPLORER_EXTENSION_RESEARCH.md`에 기록했다.
- 구현: 노트북 행 인라인에는 `새 페이지`와 `더보기`만 두고, 우클릭에는 선택, 접기/펼치기, 새 페이지, 터미널, 프로젝트 전용 개발 도구, NAS 파일 관리자에서 열기, 표시 이름 변경(F2), NAS 경로 복사를 대상 상태에 맞게 배치했다. 표시 이름 변경은 동기화·코드 참조를 깨지 않도록 물리 디렉터리 이름과 경로를 유지하고 registry의 title/revision만 갱신한다. 오래된 revision 없는 노트북은 revision 1로 안전하게 읽는다.
- 확장 연결: 서버의 고정 Open VSX origin을 통한 검색·상세 API와 5분 캐시를 추가했다. 프로젝트형 노트북에서만 선택한 `publisher.extension`을 실제 프로젝트 폴더의 `.vscode/extensions.json` recommendations에 중복 없이 추가·제거한다. 기존 `unwantedRecommendations`와 알 수 없는 필드는 보존하고 symlink·잘못된 ID·손상된 JSON은 거부한다. NAS에서 VSIX를 다운로드·자동 설치·실행하지 않으며 web compatible 결과도 `adapter-required`로 표시한다.
- 검증: 로컬 backend 전체 127개 중 119 pass·8 환경 의존 skip·0 fail, Open VSX catalog·노트북 revision·프로젝트/계정 경계·manifest 보존 unit test, Node syntax, production frontend build와 react-pdf/PDF.js version gate가 통과했다. 전용 `NAS_NOTE_STUDIO_SPEC.xlsx`와 마스터 `NAS_PROJECT_LOG.xlsx`를 artifact-tool로 갱신하고 재열기·수식 오류 검사·변경 행 렌더를 확인했다.
- 운영 검증·배포: commit `b911ee9`를 GitHub와 NAS 활성 브랜치에 fast-forward했다. NAS backend 전체 127개 중 121 pass·6 환경 조건부 skip·0 fail, Open VSX 공식 API 200, 새 무인증 API 401, 내부 3030·공개 HTTPS 200을 확인했다. 검증된 로컬 production build `main.446d91eb.js`를 배포했고 로컬/운영 SHA-256이 일치한다. `ssh`, `tailscaled`, `nginx`, `docker`, `pm2-root`, `cloudflared`는 active이고 PM2 `msp-backend`는 online/save 상태다.
- 남은 경계: 현재 단계는 안전한 확장 탐색과 VS Code workspace recommendation 연결이다. NAS 브라우저 안에서 임의 VSIX를 실행하거나 모든 VS Code 확장을 자동완성으로 제공한다고 주장하지 않는다. 실제 NAS 자동완성 확대는 언어별 LSP를 격리된 adapter로 등록하고 각 server command·workspace 파일 접근·자원 제한을 검증한 뒤 기능별로 추가한다. Chrome 운영 탭은 로그인 화면이라 최신 공개 로그인 화면까지만 확인했으며, 인증된 실제 Note Studio에서 우클릭·F2·검색·권장 추가/제거를 누르는 최종 시각 E2E만 남는다.

### 2026-09-08 전체 노트북 목록·선택 노트북 전용 보기

- 사용자 요청: 현재 노트북 목록은 유지하되 한 노트북을 선택하면 사이드바에는 해당 노트북 요소만 표시하고, 좌상단 또는 우상단의 뒤로가기 버튼으로 전체 노트북 목록에 돌아가게 한다.
- 구조 교정: 기존 `activeNotebookId`는 페이지 생성·터미널·편집 작업 대상이면서 탐색 범위처럼 사용되어 첫 노트북 자동 선택과 실제 사용자의 목록 진입을 구분할 수 없었다. 새 `sidebarNotebookId`를 별도로 두어 `전체 노트북 목록`과 `선택 노트북 전용 페이지 트리` 상태를 분리했다.
- UI 동작: 전체 보기에는 노트북 행과 새 노트북 동작만 표시한다. 노트북을 선택하면 좌상단에 짧은 `BACK`과 말줄임 처리된 노트북명을 표시하고, 해당 노트북의 페이지 트리·범위 검색·모든 하위 페이지 접기·터미널·새 페이지·더보기·파일 가져오기만 노출한다. `BACK`은 열린 문서를 강제로 닫지 않아 작성 중 내용과 자동 저장을 보존한다. 중앙 빈 화면도 전체 보기에서는 “노트북을 선택하세요”, 전용 보기에서는 선택 종류에 맞는 노트/프로젝트 작업공간으로 구분한다.
- 상태·예외: 전용 보기 ID를 기존 계정·장치 session view-state에 저장한다. 새로고침 뒤 존재하는 노트북만 복원하며 삭제·권한 회수·잘못된 ID는 전체 목록으로 자동 복구한다. 노트 직접 열기와 터미널 열기는 해당 노트북 전용 보기로 맞추고 검색어는 범위 전환 때 초기화해 다른 노트북 결과가 섞이지 않게 한다.
- 검증: `verify-note-studio-notebook-scope.mjs`를 추가해 전체 목록에서 모든 노트북 페이지 트리를 동시에 렌더링하는 회귀를 차단했다. scope·compact layout·전역 UI·window manager verifier와 production frontend build, react-pdf/PDF.js compatibility gate가 통과했다. 마스터·전용 workbook을 artifact-tool로 갱신하고 재열기, 수식 오류·문자 깨짐 검사, 변경 행 렌더를 확인했다.
- 운영 검증·배포: commit `89ea94e`를 GitHub와 NAS 활성 브랜치에 fast-forward했다. NAS에서 notebook scope·compact layout·전역 UI·window manager verifier가 모두 통과했다. 검증된 로컬 production build의 `main.8a10aea6.js`와 Note Studio lazy chunk `955.6a9cfa89.chunk.js`를 운영 배포했고 두 파일의 로컬/운영 SHA-256이 각각 일치한다. 내부 3030·공개 HTTPS 200, 필수 6개 서비스 active, PM2 `msp-backend` online, NAS checkout clean이다.
- 남은 확인: Chrome 운영 탭은 인증되지 않은 로그인 화면이므로 실제 노트북 데이터가 있는 화면에서 `노트북 선택 → 해당 페이지만 표시 → BACK → 전체 목록`, 범위 검색, 새로고침 복원을 포인터·키보드로 누르는 시각 E2E는 수행하지 않았다. 정적 UI 계약·production compile·NAS verifier·실제 운영 bundle 반영은 완료했다.

### 2026-09-08 노트북 인라인 펼침·상단 버튼 밀도 교정

- 사용자 교정: 직전 구현처럼 전체 목록에서 페이지를 완전히 숨기는 것이 아니라, 각 노트북 왼쪽 버튼으로 그 노트북의 하위 페이지를 필요할 때만 펼쳐 볼 수 있어야 한다. 동시에 전용 보기 상단의 빽빽한 버튼 배열을 정리해야 한다.
- 탐색 동작: 전체 목록의 chevron은 클릭 이벤트를 행에 전달하지 않고 해당 노트북의 페이지 트리만 인라인으로 펼치거나 접는다. 노트북 이름/행을 선택하면 기존처럼 그 노트북 전용 보기로 진입하고 `BACK`으로 전체 목록에 돌아온다. 인라인 child page를 선택해도 해당 노트북 전용 보기와 편집 문맥을 맞춘다.
- 버튼 정리: 전용 상단에는 `BACK`, 말줄임 처리된 노트북명, `새 페이지`, `더보기`만 상시 표시한다. 터미널, 모든 하위 페이지 접기, 사이드바 숨기기는 노트북 더보기 메뉴로 이동해 기능은 잃지 않고 시각 밀도만 낮췄다. 전체 보기에는 사이드바 숨기기와 새 노트북만 유지한다.
- 상태·검색: 전체 목록 펼침 상태는 `expandedOverviewNotebookIds`로 계정·장치 view-state에 저장한다. 전체 보기 검색은 노트북명만 필터링하며 서버의 page 목록을 검색어로 잘라내지 않아 펼친 트리와 페이지 수가 왜곡되지 않는다. 전용 보기 검색만 해당 노트북 페이지에 적용한다.
- 검증: notebook scope·compact layout·전역 UI contract·window manager verifier와 production build, react-pdf 9.2.1/PDF.js API+Worker 4.8.69 gate가 통과했다. 마스터·Note Studio workbook은 artifact-tool로 갱신했고 재열기, 수식 오류 0건, 변경 행 렌더를 확인했다.
- 운영 검증·배포: commit `cd0955b`를 GitHub와 NAS 활성 브랜치에 fast-forward했다. NAS에서 notebook scope·compact layout·전역 UI contract·window manager verifier가 통과했다. 검증된 로컬 production build의 `main.f780dd07.js`와 Note Studio lazy chunk `955.163c579b.chunk.js`를 운영 배포했고 두 파일의 로컬/운영 SHA-256이 각각 일치한다. 내부 3030·공개 HTTPS 200, 필수 6개 서비스 active, PM2 `msp-backend` online, NAS checkout clean이다.
- 남은 확인: 자동 브라우저에는 인증된 NAS 사용자 세션이 없어 실제 여러 노트북 화면에서 chevron, 행 진입, BACK, 좁은 폭과 키보드 포커스를 누르는 시각 E2E는 수행하지 않았다. 정적 UI 계약·production compile·NAS verifier·운영 bundle 반영은 완료했다.

### 2026-09-14 NAS Tailscale 장치 키 만료 진단

- 사용자 증상: 터널 오류가 표시되고 Tailscale을 통한 NAS 접속이 되지 않는다.
- 확인 결과: 현재 Windows 장치 `chan`의 Tailscale 서비스는 Running/Automatic이고 tailnet 접속도 정상이다. NAS `chanyoung`(`100.80.39.112`)은 offline, 마지막 접속은 `2026-09-11T02:54:28.1Z`이며 node key 만료 시각은 `2026-09-12T17:20:29Z`다. `tailscale ping`은 `peer's node key has expired`, SSH 22번 포트는 timeout이다.
- 분리 진단: `https://filemanager-nas.com`은 cache-bypass 동적 요청에서 HTTP 200이므로 NAS의 공개 Cloudflare 경로와 웹 원본은 현재 응답한다. 이번 원격 관리 장애의 직접 원인은 Cloudflare 터널 전체 중단이 아니라 NAS Tailscale 장치 키 만료다.
- 필요한 복구: NAS 로컬 콘솔에서 `sudo tailscale up --force-reauth`를 실행하고 표시되는 로그인 URL을 승인한 뒤, Tailscale 관리 콘솔의 해당 NAS 장치에서 key expiry 비활성화를 검토한다. 항상 켜진 서버의 만료 비활성화는 연결 중단을 막지만 장치 탈취 시 위험이 커지므로 신뢰된 NAS에만 적용하고 장치 분실·교체 시 즉시 revoke한다.
- 현재 경계: Tailscale SSH 자체가 만료된 node key 때문에 차단되어 원격 명령으로 재인증을 시작할 수 없다. 재인증 후 `tailscale ping`, SSH, `tailscaled`, nginx, Docker, PM2, cloudflared를 다시 검증해야 한다.

### 2026-09-15 NAS Tailscale·Cloudflare 동시 오프라인 재확인

- 사용자 요청: NAS에서 동일한 연결 장애가 다시 보여 현재 상태를 재검사한다.
- 측정 결과: Windows `chan`의 Tailscale 서비스는 Running/Automatic이지만 NAS `chanyoung`(`100.80.39.112`)은 offline, 마지막 접속 3일 전이며 `peer's node key has expired`가 계속 발생한다. Tailscale ping과 SSH 22번 포트는 timeout이다.
- 공개 경로 정정: 2026-09-14 점검 당시 cache-bypass 요청에서 HTTP 200이었던 `https://filemanager-nas.com`은 2026-09-15 현재 HTTP 530, 본문 `error code: 1033`이다. 이는 Cloudflare가 정상 `cloudflared` connector를 찾지 못하는 상태다. 따라서 현재는 Tailscale 만료뿐 아니라 NAS 전원·OS 부팅·네트워크 또는 cloudflared 기동도 함께 실패한 상태이며, 전날의 공개 터널 정상 관측을 현재 상태로 재사용하면 안 된다.
- 원격 경계: Tailscale SSH와 Cloudflare Tunnel이 동시에 끊겨 현재 확보된 원격 관리 경로가 없다. 로컬 콘솔이나 별도 대역외 관리 경로가 복구되기 전에는 내부 서비스 상태 확인·재시작·Tailscale 재인증을 원격 수행할 수 없다.
- 복구 후 검증 순서: 전원/부팅 확인 → 호스트 네트워크 → `tailscaled` 재인증 및 key expiry 정책 → `cloudflared` active/log → nginx·Docker·PM2 → 내부 3030 → 공개 HTTPS 순서로 확인한다.
- 2026-09-15 09:55 KST 전원 추적: 원격 전원 신호 후 공개 터널은 약 10초 사이 HTTP 530에서 200으로 복구했고 후속 cache-bypass 요청도 200이다. 이는 NAS 부팅·인터넷·`cloudflared`·웹 원본이 다시 동작한다는 관측이다. 그러나 NAS Tailscale은 계속 `offline, last seen 3d ago`, SSH 22는 timeout이므로 node key 만료는 전원 복구와 별개로 남아 있다.

### 2026-09-20 모바일 OS 공유 목록을 통한 NAS 백업 가능성 검토

- 사용자 질문: iPhone 또는 Samsung 갤러리·파일·카카오톡 등에서 공유를 누를 때 NAS가 대상 목록에 나타나 사진과 여러 파일을 백업할 수 있는가.
- 현재 코드 확인: 저장소에는 iOS/Android 네이티브 앱이나 OS 공유 수신 등록이 없다. `frontend/public/manifest.json`에도 PWA `share_target`이 없다. 웹에는 `TransferContext.startUpload`와 인증된 `/api/file`, `/api/file/chunk`의 다중·재개 가능한 업로드 기반이 있다. 따라서 현재 설치형 공유 대상 기능은 미구현이며 서버 업로드 경로를 재사용하는 설계는 가능하다.
- 공식 플랫폼 경계: Android는 `ACTION_SEND`/`ACTION_SEND_MULTIPLE`와 MIME intent filter로 Sharesheet 수신 앱을 등록한다. 설치형 Android PWA `share_target`도 선택지지만 iOS Share Sheet의 수신 대상은 iOS 앱 Share Extension이 필요하다. iOS 확장은 `NSItemProvider`로 전달받은 항목을 읽고 대용량·백그라운드 업로드에는 공유 컨테이너/URLSession 설계가 필요하다. KakaoTalk을 포함한 발신 앱이 실제 파일을 OS 공유 기능으로 제공한 경우에만 수신 가능하며 앱별 동작은 기기 실험으로 확인해야 한다.
- 권장 흐름: 공유 → NAS 대상 → 로그인 계정·저장 폴더·파일 수/용량 확인 → 사용자 확정 → 계정 root/쿼터/중복명/파일형식 검증 → 재개 가능한 업로드 → 서버 수신 해시·완료 확인. 공유로 선택해 보내는 백업과 갤러리 전체 자동 백업은 별도 기능·권한 범위로 구분한다.
- 미완료·다음 작업: 이번 요청은 가능성 확인이며 앱/서버 코드는 변경하지 않았다. 앞서 보고된 사용자 폴더가 `/users` 대신 상위 root에 생성되는 문제의 실제 경계 검증이 끝나기 전에는 모바일 수신 경로를 운영 배포하지 않는다. 이후 Android·iOS 앱/확장, 계정 인증, 대용량 전송 정책, 실제 Samsung Gallery/Files·iOS Photos/Files·KakaoTalk 기기별 테스트가 필요하다.

### 2026-09-20 모바일 공유 수신의 플랫폼 승인·권한 재확인

- 사용자 질문: iPhone·Samsung에서 NAS가 공유 대상으로 확실히 동작하는지, 플랫폼/기기에서 어떤 허가가 필요한지 확인한다.
- 공식 문서 검증: iOS는 설치된 iOS 앱의 Share Extension과 지원 항목 선언이 필요하다. Android는 앱의 `ACTION_SEND`/`ACTION_SEND_MULTIPLE` MIME intent filter가 필요하다. 두 OS 모두 사용자가 명시적으로 선택해 공유한 항목의 수신은 사진 보관함 전체 접근 권한과 구별된다. NAS 로그인·업로드 권한은 별도다.
- 배포 조건: iPhone 본인 기기 개발 테스트는 Mac/Xcode와 무료 Apple Account로 가능하지만, 다른 사용자에게 TestFlight/App Store로 배포하려면 Apple Developer Program 가입이 필요하다(공식 안내 연 US$99 또는 현지 통화). TestFlight 외부 테스터용 첫 빌드는 Apple 검토 대상이다. Android는 별도 Samsung 공유 메뉴 승인 없이 APK를 배포할 수 있으나 스토어 외 설치는 사용자 설치 허용이 필요하고, Android 개발자 검증 제도는 2026-09-30 일부 국가부터, 2027년 전 세계로 확대 예정이다. Google Play/Galaxy Store 배포는 각 스토어 절차가 별도다.
- 권한 경계: 수동 공유 대상 기능만 만들 때 iOS PhotoKit 보관함 전체 접근이나 Android 미디어 전체 읽기 권한을 기본 요구하지 않는다. 자동으로 갤러리 전체를 탐색·백업하는 기능은 별도 동의/권한 설계가 필요하다. 공유 발신 앱이 실제 파일 대신 링크·텍스트만 보내거나 지원하지 않는 유형이면 동일하게 파일 백업을 보장할 수 없으므로 KakaoTalk 포함 실제 기기·콘텐츠별 검증이 필요하다.
- 검증·미완료: Apple/Android 공식 문서를 재확인했으며 앱 설치·기기별 공유·업로드 완료는 테스트하지 않았다. 워크북 읽기에서 기존 한국어 mojibake가 보여 이 질문의 범위를 넘어 수정하지 않았다. 다음 안전 작업은 수신 앱의 최소 프로토타입 후 iOS Photos/Files 및 Samsung Gallery/My Files/KakaoTalk 실기기 테스트와 NAS 계정 root·쿼터 검증이다.

### 2026-09-20 소수 사용자 링크 배포 시 승인 조건

- 사용자 질문: 본인만 또는 링크를 받은 소수만 쓰는 모바일 공유 백업 앱도 플랫폼 인증·심사가 복잡한가.
- iOS 공식 배포 조건: 무료 Apple Account/Xcode는 본인 기기 개발 테스트용이고 주기적 재프로비저닝 제한이 있다. 다른 사용자에게 TestFlight 링크를 제공하려면 유료 Apple Developer Program과 외부 첫 빌드 TestFlight 검토가 필요하며 베타 빌드는 90일 후 만료된다. App Store의 미등록(unlisted) 앱은 직접 링크로만 발견되지만 정식 App Review와 별도 미등록 배포 신청이 필요하고, 링크 보유자는 누구나 설치 가능하므로 NAS 로그인/초대 승인으로 사용 권한을 제한해야 한다. Ad Hoc 기기 지정 배포도 유료 멤버십 영역이다.
- Android 공식 소수 배포: 스토어 밖 APK 직접 배포가 가능하나 설치 출처 허용 및 기기 정책 확인이 필요하다. 2026년 개설된 무료 Android Developer Console 제한 배포 계정은 비상업적 취미/학습용 앱을 최대 20대에 QR/링크·사용자 동의 방식으로 등록할 수 있고 정부 신분증 제출은 요구하지 않는다. 향후 Android 개발자 검증 확대를 고려하면 장기 소수 배포 후보로 검토한다. 사용 목적이 이 계정 자격에 맞는지는 실제 신청 시 확인한다.
- 보안·다음 단계: 배포 링크의 비공개성과 NAS 자료 접근 권한은 별개다. 앱 설치 뒤 NAS 계정 인증·초대/허용 목록·기기/토큰 취소·계정 root/쿼터 검증이 필요하다. 이번 요청은 정책 조사만 수행했으며 앱 구현·심사 신청·실기기 테스트는 하지 않았다.

### 2026-09-20 Apple 개발자 가입 비용 질문

- 사용자 질문: 소수 사용자 iPhone 앱 배포에 필요한 Apple Developer Program 가입비가 비싼가.
- Apple 공식 안내 재확인: 연 US$99 또는 등록 지역의 현지 통화 가격이며, 세금/결제 최종액은 가입 화면에서 확인한다. 본인 기기 개발 테스트는 무료 Apple Account로 가능하다. 무료 계정은 다른 사용자에게 안정적으로 앱을 배포하는 수단이 아니며, TestFlight/App Store/Ad Hoc 소수 배포는 유료 멤버십이 필요하다.
- 이번 요청은 가격 질문에 대한 답변만 수행했다. 가입·결제·앱 구현은 하지 않았다.

### 2026-09-20 유료 Apple 개발자 가입 없이 iPhone 공유 메뉴 사용

- 사용자 정정: 유료 가입을 하지 않을 경우 본인만 사용할 수 있는지 묻는다. 앞선 답변은 무료 네이티브 앱 개발 테스트와 무료 대체 수신 경로를 구분하지 못했다.
- Apple 공식 문서 확인: 무료 Personal Team의 iOS 네이티브 앱은 본인 기기 개발 테스트에 초점을 두며 프로비저닝은 7일 후 만료된다. 타인에게 일반 앱으로 안정적 배포하려면 유료 개발자 프로그램이 필요하다.
- 무료 대안: iPhone 단축어(Shortcuts)는 `공유 시트에 표시` 설정으로 다른 앱의 공유 목록에서 실행될 수 있고, 입력 유형을 파일·이미지 등으로 제한할 수 있다. 단축어는 iCloud 링크로 다른 사용자에게 공유할 수 있으며 `Get Contents of URL`의 POST 요청 본문으로 파일을 보낼 수 있다. 여러 항목은 `Repeat with Each`로 순차 처리하는 설계가 가능하다. 이는 iOS 앱/Share Extension 배포가 아니므로 Apple Developer Program 가입비가 필요하지 않다.
- 한계·보안: 단축어 링크에 NAS 비밀번호·장기 토큰을 내장하지 않는다. 사용자별 인증, 업로드 API 형식, 대용량/백그라운드 전송의 안정성, 사진·파일·KakaoTalk의 실제 입력 유형은 프로토타입/실기기로 검증해야 한다. 웹 업로드는 별도 무료 대안이나 iOS 공유 목록에 전용 앱 아이콘이 뜨는 것과는 다르다.
- 이번 요청은 조사와 정정만 수행했으며 단축어/서버 코드는 구현하지 않았다.

### 2026-09-20 NAS 루트 사용자 폴더·잡다한 파일 정리 착수 — 원격 접근 대기

- 사용자 요청: `/mnt/nas` 루트에 사용자 이름으로 생성된 폴더의 원인과 관련 기능 전체를 조사하고 `/users` 경계를 정리한다. 실제 루트의 비시스템 잡다한 파일은 마스터 `dntdlzz` 개인 공간으로 옮기고, 필요하면 실제 사용량에 맞춰 해당 계정 quota를 조정한 뒤 확인된 잔여물만 삭제한다. 사용자는 NAS 전원을 켰다고 보고했다.
- 현재 연결 측정: 로컬 Tailscale은 online이나 NAS `chanyoung`(`100.80.39.112`)은 `offline, last seen 8d ago`, `peer's node key has expired`다. Tailscale ping 실패, SSH TCP 22 실패가 재검사에서도 지속됐다. 공개 `https://filemanager-nas.com`은 HTTP 200으로 원본 웹은 살아 있으나 Tailscale/SSH 복구의 증거는 아니다. Chrome 새 탭의 NAS 웹은 로그인 화면이고 기존 세션이 없어 관리자 루트도 읽지 못했다.
- 이전 확인과 코드 대조: 2026-09-06 실제 NAS 조사에서 과거 `/mnt/nas/<loginId>`, `/mnt/nas/USERS/<loginId>`, `/mnt/nas/users/<loginId>`가 혼재했고 최근 승인 계정은 `/users/<loginId>`였다. 현재 `backend/index.js`의 신규 승인 경로는 `/users/<loginId>`지만, 레거시 `rootPath`를 보존하는 `normalizeApprovedUser`와 `backend/storageQuota.js`의 `normalizeRelativeRoot` 때문에 기존 잘못된 root를 계속 사용할 수 있다. `backend/nasRoutes.js`의 장치/파일 기반 경로, `backend/chatRoutes.js`·`chatRetentionEngine.js`의 받은 파일 경로도 user.rootPath 또는 privileged NAS 전체 root를 사용한다. 마스터/관리자의 전체 루트 탐색은 의도된 권한이므로 개인 quota root와 구분해야 한다.
- 미실행: NAS의 실제 루트 항목·계정 DB·파일 소유자/크기/참조 여부를 보지 못했으므로 마이그레이션, quota 변경, 삭제, 코드 배포는 하지 않았다. 기존 한국어가 깨진 workbook은 읽기만 하고 수정하지 않았다. 공개 사이트 로그인 정보를 다시 입력하거나 권한을 우회하지 않았다.
- 다음 안전 조치: NAS의 Tailscale node key를 신뢰된 로컬 콘솔에서 재인증해 SSH를 복구한다. 그 뒤 DB의 각 account root와 `/mnt/nas` 전체 1단계 항목을 realpath·용량·소유자·시스템 참조로 분류하고 백업·해시 검증·서비스 일시정지 계획을 세운 다음에만 이동/삭제한다. 실제 항목 분류가 끝나기 전에는 `dntdlzz` quota 증가량이나 삭제 대상을 추정하지 않는다.

### 2026-09-20 NAS 루트 읽기 재시도

- 사용자 요청: NAS 루트와 계정 경로를 다시 읽어본다.
- 재측정: 로컬 git 작업 트리는 clean, 공개 사이트는 HTTP 200이다. 그러나 Tailscale의 NAS `chanyoung`은 계속 `offline, last seen 8d ago`, `peer's node key has expired`이며 ping과 SSH TCP 22가 실패한다. 따라서 실제 `/mnt/nas`와 `members.json`은 읽지 못했다.

### 2026-09-20 LAN 경유 NAS 실측과 루트 정리 사전 검증

- Tailscale 노드 키는 여전히 만료되어 있으나, 같은 LAN의 `192.168.45.30`에 기존 NAS SSH 호스트 키를 대조한 뒤 접속했다. 원격 `whoami=limchanyoung`, `hostname=chanyoung`; 공개 사이트 HTTP 200도 별도로 확인했다. 따라서 전원 꺼짐이 아니라 Tailscale 인증 경로 문제였다.
- `/mnt/nas`는 약 1.968TB, 사용 약 88.48GB, 가용 약 1.779TB. 승인 계정 24개 중 `123`은 `/USERS/123`, `cksdud`·`rnrnrn`·`korea101`·`dltjddyd`는 루트 직하위 개인 경로이며 최근 계정은 `/users/<id>`이다. `admin`과 `dntdlzz`의 개인 영역은 `/users/<id>`이고 마스터의 전체 NAS 탐색 권한은 별도이다.
- 루트 항목을 정확히 분류했다. `.agent_incoming`, `.agent_versions`, `.nas_trash`, `.upload_tmp`, `backup`, `backups`, `chatdata`, `chat_tmp`, `tools`, `users`는 서비스/복구 경로라 이동하지 않는다. 대문자 `USERS` 안에는 `123`과 `dntdlzz` 자료만 있다. 루트의 나머지 개인 문서·폴더 26개는 `dntdlzz` 개인 영역의 날짜별 보존 폴더로 이동할 대상이다. `/사진`을 가리키는 활성 공유 링크 2개는 경로 동시 수정이 필요하다.
- 유실 방지를 위해 원본을 영구 삭제하지 않고 동일 파일시스템 rename으로 보존하며, 기존 계정명 루트 폴더 7개와 `USERS` 하위 2개는 각 계정의 `이전 루트 데이터`로 분리한다. `dntdlzz`의 계획 이동량은 약 50.56GB, 계획 quota는 64GiB이다. `members.json`, `shares.json`, 사용량 캐시를 백업한 후 서비스 정지 상태에서 이동·경로 정규화·공유 링크 갱신을 실행한다. 검사 스크립트의 `--plan`은 24계정·35이동·공유 2개로 통과했으며, 아직 `--apply`는 실행하지 않았다.
- 코드 수정 준비: 모든 개인/용량 경로를 `/users/<loginId>`로 정규화하고 신규 ID에 경로 구분자·상위 경로를 거부하며, 채팅의 `받은 파일`도 특권 계정에서 NAS 루트가 아닌 개인 영역으로 향하게 했다. Windows backend 전체 테스트 128개 중 120 통과·8 환경상 건너뜀, 실패 0. 운영 적용과 Linux 검증은 아직 남았다.

### 2026-09-20 NAS 루트 경계 운영 적용 및 검증

- 코드/사전 기록을 활성 브랜치 `cleanup/git-tracking-2026-06-08`의 `5255cdf`로 푸시하고 NAS 작업 트리에 fast-forward 적용했다. 운영 직전 one-off 검사 결과 24계정·35이동·기타 루트 자료 26개·사진 공유 링크 2개·마스터 64GiB가 다시 일치했다.
- root PM2의 `msp-backend`를 중지한 상태에서 계정 메타데이터/공유 링크/사용량 캐시를 `/home/limchanyoung/runtime-backups/my-service-platform/root-boundary-2026-09-20`에 제한 권한으로 백업하고, 같은 파일시스템 rename으로 35개 항목을 이동했다. 원본 내용을 영구 삭제하지 않았다. 과거 계정명 루트 폴더는 각 계정의 `/users/<id>/이전 루트 데이터`에, 비시스템 루트 자료는 `/users/dntdlzz/루트에서 정리됨/2026-09-20`에 보존했다. 대문자 `USERS`는 두 하위 폴더 이동 후 빈 디렉터리만 제거했다.
- 검증: 루트 1단계에는 `.agent_incoming`, `.agent_versions`, `.nas_trash`, `.upload_tmp`, `backup`, `backups`, `chat_tmp`, `chatdata`, `tools`, `users`만 남는다. 24/24 계정의 `rootPath`와 `personalRootPath`가 `/users/<loginId>`이며 마스터 `dntdlzz` quota는 64GiB, 개인 영역 실측은 약 50.56GB다. `/사진`을 참조하던 두 공유 대상의 수정 경로가 모두 존재하고, 백업 및 완료 마커도 존재한다. NAS Linux quota 테스트 6/6 통과, PM2 online, 로컬 HTTP 200, 공개 사이트 HTTP 200, NAS Git 작업 트리 clean이다. 재시작 직후 첫 HTTP 검사는 기동 경합으로 실패했으나 8초 후 재검사에서 200을 확인했다.
- 남은 구분: Tailscale 노드 키 만료는 별도 접속 문제로 그대로이며 이번 LAN 경유 정리와 무관하다. `docs/NAS_PROJECT_LOG.xlsx`의 기존 한글 문자열/시트명이 이미 대량 깨져 있어 추가 편집이 무관 데이터까지 손상시킬 위험이 있다. 따라서 이번 변경 사항은 우선 이 릴레이에 정확히 기록하고 workbook 복원 후 관련 시트 반영을 보류한다. 운영 사용자 UI의 계정별 열람/공유 클릭까지는 직접 재현하지 못했으므로 후속 확인이 필요하다.

### 2026-09-20 루트 정리 후 채팅·받은 파일·보관 정책 교차 점검

- 사용자 요청: 이전에 설정한 채팅, `받은 파일`, 삭제 처리 기간 등이 계정 경로 정리로 틀어졌는지 조사하고 수정한다.
- 실제 결함: 채팅 저장은 MASTER/MANAGER의 개인 `/users/<id>/받은 파일`로 향하는데, 채팅 `viewerOpenTarget`과 저장 이력의 요청 경로는 이전처럼 `/받은 파일`이었다. 특권 계정의 파일 관리자에서는 `/`가 NAS 전체 루트라 저장 후 열기가 다른 경로를 가리킨다. 일반 계정은 개인 루트 기준 `/받은 파일`이 맞다. 첨부 임시 업로드의 quota 검사에는 NAS 루트의 임시 경로가 전달되어 특권 계정 개인 할당량을 우회할 수 있었고, 받은 파일로 복사할 때는 수신자 quota 검사가 없었다.
- 수정: 저장 물리 경로와 UI 요청 경로를 권한별 access root에서 계산하는 공통 helper를 추가했다. 일반 계정은 `/받은 파일`, MASTER/MANAGER는 `/users/<id>/받은 파일`을 반환하고 저장 이력 조회도 동일한 access root로 확인한다. 채팅 임시 첨부 생성과 수신자 저장 전에 개인 할당량/물리 여유를 검사하며 복사 전후 사용량 캐시를 무효화한다. 보관 기간 값 자체는 임의로 바꾸지 않았다.
- 운영 읽기 검증: `messages.json` 123건 중 30일 초과 0건, 첨부 묶음 2건 중 만료 0건, 실제 수신 파일 1건은 약 19일 경과했다. 이전 루트에서 보존 폴더로 옮긴 `받은 파일` 디렉터리는 모두 비어 있었다. `msp-backend`의 최근 retention 로그는 startup 성공, archived/removed 0을 보고했다. 수신 파일 30일, 발신 임시 첨부 30일, pending 첨부 24시간, 메시지 30일 후 `chatdata` 아카이브 정책은 기존 그대로다.
- 현재 검증 경계: Windows backend 전체 테스트 131건 중 123 통과·8 환경상 skip·실패 0. 로그인된 실제 일반/관리자/마스터 화면의 첨부 저장→열기 클릭과 30일 시계 이동 통합 시험은 아직 하지 않았다. workbook 기존 한글 손상 때문에 관련 시트는 쓰지 않고 본 릴레이에 근거를 보존했다.
- 운영 적용: `939069c`를 GitHub와 NAS 활성 브랜치에 fast-forward하고 Linux 경로·quota 회귀 테스트 9/9 통과 후 root PM2 백엔드를 재시작·저장했다. 내부 `127.0.0.1:3030`과 공개 사이트가 HTTP 200, NAS Git 작업 트리 clean이다. 재시작 뒤 retention은 메시지 123건·첨부 묶음 2건 유지, 삭제/아카이브 0건으로 성공했다. 이전 루트 계정들의 보존된 `받은 파일` 디렉터리도 모두 비어 있어 보관 대상이 빠진 사례는 확인되지 않았다. 실제 계정 UI E2E는 여전히 확인 필요하다.

### 2026-09-20 채팅 저장·보관 전체 재검증 진행

- 사용자 요청: 앞선 계정/채팅 경로 수정이 실제 사용자 흐름과 예전 보관 정책 전체에서 맞는지 끝까지 시험하고 결함은 해결한다.
- 실사용 UI는 Chrome의 공개 사이트를 열었으나 인증 세션이 없어 로그인 화면에서 대기 중이다. 비밀번호를 자동 입력하거나 기존 계정에게 시험 메시지를 보내지 않았다. 사용자가 브라우저에 직접 로그인하면 일반/특권 계정의 첨부 저장·열기·재다운로드 흐름을 육안 확인할 수 있다.
- 격리 코드 시험에서 확인한 결함: 같은 메시지의 `받은 파일에 저장` 재시도는 기존 파일을 중복 복사해 용량을 소비했다. 일부만 사라져 재다운로드하는 경우에도 전부 다시 복사했다. 24시간 pending/canceled 첨부 묶음 정리는 새 첨부 요청이 있어야 실행되어 서버 유휴 시 방치됐다. 만료 파일 삭제 실패에도 첨부 메타데이터는 제거될 수 있었고, 메시지 아카이브 후 live JSON 정리 전 장애가 나면 재시도 시 중복 JSONL 기록이 생길 수 있었다.
- 수정·테스트: 수신 파일 복사를 별도 helper로 분리해 저장 이력이 유효하면 중복 복사를 거부하고, 일부만 누락되면 필요한 원본만 재복사·quota 계산한다. 원본/용량 검사 실패 시 복사하지 않으며 중간 복사 실패의 새 결과물은 되돌린다. 서버 시작·매시간 retention에 pending 묶음 정리를 포함하고, 24시간/30일 만료 기준과 실패 시 기록 보존을 확인한다. 메시지 archive ID를 월별 파일에서 확인해 장애 재시도 시 중복 기록을 막는다. 운영 파일 대신 OS 임시 디렉터리의 테스트용 JSON·파일로 정상/만료/재시도/충돌을 시험했다. 현재 로컬 격리 시험 9건 통과, 운영 적용 전이다.
- 운영 read-only 사전 확인: 실제 `chatAttachments.json` 2건은 모두 sent이고 24시간 초과 pending 묶음은 0건이다. 정책 수치(메시지·발신 첨부·수신 파일 30일, pending 24시간)를 바꾸지 않았다. 기존 workbook은 한글 문자열이 깨진 상태라 추가 편집을 보류하고 이 릴레이에 정확히 기록한다.
- 운영 적용·재검증: 수정 커밋 `16f7654`를 원격과 NAS 활성 브랜치에 fast-forward했다. NAS Linux의 새 경로/보관 테스트 12/12 통과, Windows backend 전체 140건 중 132 통과·8 환경상 skip·실패 0이다. 운영 데이터를 재확인해 메시지 123건, sent 첨부 묶음 2건, 만료 pending 0건인 상태에서 root PM2 `msp-backend`를 재시작·저장했다. 재시작 후 PM2 online/unstable restart 0, 내부 HTTP 200, 공개 HTTPS 200, startup retention의 삭제 0건·메시지 123건·첨부 2건 유지·pending 삭제 0건을 확인했다. PM2 error.log의 JSON 파싱/중단된 multipart 오류는 마지막 수정 시각이 이번 재시작 전인 2026-09-19 22:01 KST이므로 이번 배포의 새 오류는 아니다.
- 남은 실제 화면 검증: 공개 Chrome 탭이 `/login`이고 사용자의 로그인 응답이 아직 없어 실계정 첨부 저장→열기와 재다운로드, 일반/관리자/마스터 화면별 경로 확인은 완료했다고 주장하지 않는다. 운영 계정에 시험 메시지를 발송하지 않았고 운영 보관 시계를 변경하지 않았다. 사용자가 직접 브라우저 로그인 후 읽기 위주 UI 검증을 재개한다. `docs/NAS_PROJECT_LOG.xlsx`는 기존 한글 손상 복원 전 편집 보류다.

### 2026-09-20 웹 동시 접속·로그아웃 동작 진단

- 사용자 요청: 현재 동시 접속과 로그아웃 동작을 살펴보고 자체적으로 오류를 찾아 보완 필요 지점을 보고한다. 이번 턴은 진단 요청으로 해석해 운영 세션 강제 종료나 인증 코드 변경은 하지 않았다.
- 확인된 동작: 정상 비밀번호 로그인에서 기존 세션이 있으면 409 선택창을 내며 `allow`는 세션 추가, `replace`는 기존 세션 기록 초기화와 해당 연결 소켓 종료를 수행한다. 일반 로그아웃은 해당 sessionId만 목록에서 제거하고 쿠키를 지운다. 세션 유지 선택은 사용자별 설정이며 일반 토큰 1일/유지 토큰 30일이다. 일반 세션은 마지막 소켓 연결이 끊어진 뒤 기본 60초가 지나면 목록에서 제거된다.
- 코드상 결함/위험: 일반 로그아웃은 해당 인증 소켓을 서버에서 직접 끊지 않는다. 따라서 클라이언트가 소켓을 닫기 전 기존 회의·커서·아이콘 이벤트 핸들러가 살아 있을 수 있고, 관리자 온라인 표시는 연결 소켓을 기준으로 계산된다. 로그인 충돌 검사는 `activeSessions`를 그대로 세며 만료 JWT에 해당하는 항목을 주기적으로 제거하지 않는다. 소켓 없이 발급된 세션이나 영속 세션은 기록이 남아 재로그인 때 잘못된 충돌 창을 유발할 수 있다. 반대로 비영속 세션은 네트워크 단절 60초 후 제거되어 아직 만료되지 않은 브라우저 토큰도 무효가 될 수 있다. 로그아웃 API 실패 시 프런트는 로컬 사용자만 지우고 쿠키·서버 세션은 남길 수 있다. 인증/동시접속 회귀 테스트는 현재 별도로 확인되지 않았다.
- 운영 읽기 전용 집계: 24계정에 activeSessions 18개, 복수 세션 계정 5개, 발급 시각이 명목 토큰 기간(비영속 1일/영속 30일)을 넘은 기록 8개다. 토큰 갱신 시 발급 기록의 갱신 여부는 확인하지 않았으므로 이 8개를 모두 실제 무효 세션으로 단정하지 않는다. 세션 ID·토큰·계정명은 출력하거나 기록하지 않았다.
- 다음 안전 작업: 세션 수명/충돌 판단을 별도 모듈과 격리 테스트로 검증하고, 로그아웃·교체·계정 비활성화 시 해당 소켓 즉시 차단, 다중 탭/단절/재연결 정책을 명시한 뒤 실제 두 브라우저·두 기기에서 E2E 확인한다. 공개 사이트 브라우저는 직전 확인 시 로그인 화면이라 실제 계정 UI 조작은 아직 미검증이다. 기존 workbook의 한국어 손상이 있어 관련 시트 수정은 복원 후 보류한다.

### 2026-09-20 전원 종료 후 다른 장소 로그인 충돌 보고

- 사용자 보고: 이전 PC에서 로그아웃하지 않고 전원을 끈 뒤 다른 장소에서 같은 계정으로 접속하면 동시 로그인 여부를 묻는 현상이 가장 잦았다. 이는 사용자의 체감 보고이며 이번 턴에 실제 두 PC로 재현한 결과는 아니다.
- 코드 대조: `/api/login`은 `activeSessions.length > 0`만으로 충돌을 결정하며 현재 소켓 접속/장치 전원 상태는 검사하지 않는다. `loginPersistenceEnabled`가 켜진 세션은 소켓 disconnect에서 제거하지 않는다. 꺼진 PC의 영속 세션이 서버 장부에 남으면 다른 장소에서 즉시 409 선택창이 뜬다. 유지가 꺼진 세션도 연결 종료 감지 후 기본 60초의 정리 유예와 감지 지연 동안 동일 창이 뜰 수 있다. 이는 코드상 재현 가능한 원인 설명이며 실제 사용자 당시 설정은 아직 미확인이다.
- 정책 구분: 전원 종료는 로그아웃과 동일하지 않다. 유지 세션의 토큰은 PC 재부팅 후에도 유효할 수 있으므로 무조건 삭제하거나 다른 기기의 접속으로 조용히 교체하면 안 된다. 다만 현재 UI의 `이미 로그인`은 `지금 온라인`과 `오프라인이지만 유효한 로그인 기록`을 구분하지 않아 오해를 만든다.
- 다음 작업: 서버가 실제 연결 중인 세션과 오프라인 유효 세션을 분리 표시하고, 만료/유실 기록을 정리하는 정책을 설계한다. `동시 접속 허용`, `기존 세션 종료`, `취소`의 영향 범위를 명시한 뒤 전원 끄기/강제 종료/브라우저 닫기/일시적 네트워크 단절/재부팅을 두 기기에서 검증한다. 이번 턴은 진단과 기록만 했으며 인증·운영 세션은 변경하지 않았다.

### 2026-09-20 오프라인 로그인 기록 구분 및 마지막 작업 복구

- 사용자 요청: 전원 종료 후 다른 장소에서 같은 계정으로 로그인할 때 나타나는 동시 접속 안내를 해결하면서, 파일/페이지 등 마지막 작업으로 돌아가는 버튼을 새 로그인 직후에만 제공한다. 다른 파일이나 작업을 열면 버튼은 사라져야 한다. 사용자 선택으로 꺼진 PC의 유효 로그인 기록은 실제 온라인 접속과 구분해 유지/종료를 직접 선택하게 한다.
- 인증 변경: 로그인 충돌 판단 전에 만료 세션 기록을 정리하고 서버에 연결된 Socket.IO session ID로 온라인/오프라인 유효 세션 수를 구분한다. 새 세션과 유지 설정 갱신 시 토큰 만료 시각을 세션 기록에도 넣는다. 일반 로그아웃은 해당 session ID의 소켓을 서버에서 즉시 끊는다. 새 로그인 선택창은 오프라인 기록의 의미를 설명하고 기존 기록 유지/종료/취소를 제공한다. 전원 종료만으로 유효한 영속 로그인 토큰을 임의 폐기하지 않는다.
- 복구 변경: 계정별 기존 `workspace-session` view-state 원장에 마지막 파일/폴더/앱 포인터만 저장한다. 새 로그인 시 해당 계정의 이전 작업이 여전히 접근 가능할 때만 상단 아래에 복구 버튼을 제안하고, 파일·폴더·노트/문서 앱·채팅/AI 등 다른 작업을 열면 제안을 닫는다. 버튼을 누르면 대상 파일/앱을 열고 기존 PDF 페이지/줌, 코드 커서, 노트 페이지/블록 등 개별 view-state 복원을 재사용한다. 타 계정 경로, 삭제된 항목, 지원하지 않는 앱은 제안하지 않는다. OnlyOffice 내부 문자 커서처럼 기존에 캡처하지 못하던 위치를 새로 지원한다고 주장하지 않는다.
- 로컬 검증: Windows backend 전체 144건 중 136 pass·8 환경 skip·0 fail, 신규 세션 분류 5건 및 복구 제안 2건 통과. 프런트 production compile, PDF.js API/Worker gate, window manager verifier, backend 구문/whitespace 검사가 통과했다. Windows Jest 기본 jsdom은 기존 native `canvas.node` 부재로 실행되지 않아 신규 순수 테스트에 Node 환경을 지정해 통과했다. 프런트 빌드는 기존 중복 ESLint 플러그인 충돌을 피해 ESLint 플러그인만 끄고 compile했다.
- 운영 적용: `8be7320`을 활성 브랜치에 push하고 NAS 작업 트리에 fast-forward했다. 운영 인증 원장 `backend/data/members.json`을 내용 노출 없이 권한 600의 별도 백업으로 보존한 후, Windows에서 빌드한 프런트를 NAS 임시 스테이징에 전송하고 `/var/www/html`에 index 마지막 순서로 반영했다. 배포 파일 SHA-256을 스테이징/운영 위치에서 대조했으며 root PM2 `msp-backend`를 재시작·저장했다. NAS 자체 신규 테스트 5건/구문 검사 통과, backend/public/bundle HTTP 200, 무인증 view-state 401, PM2 online·재시작 횟수 3을 확인했다. 이미 로그인된 Chrome 탭을 새로고침해 NAS 파일 관리자 표시 및 브라우저 오류 로그 0건을 확인했다.
- 미검증 경계: 실제 서로 다른 두 PC의 전원 종료·재부팅·동시 로그인 선택과 새 로그인 직후 복구 버튼 클릭/다른 파일 열기 자동 소멸은 아직 실계정 E2E로 확인하지 못했다. 기존 로그인 탭의 새로고침은 이 흐름을 대체하지 않는다. 기존 `docs/NAS_PROJECT_LOG.xlsx`는 이미 한국어 문자열/시트명이 손상되어 있으므로 복원 전 추가 편집을 보류하고 안전한 릴레이에 변경 경계를 기록한다.

### 2026-09-20 NAS Drive 계정 제거 즉시 반영 및 PDF 표시 반복 수정

- 요청: 드라이버에서 제거한 계정이 Windows 파일관리자 좌측 NAS 목록에서 곧바로 사라지게 하고, 전체 상태 표시·UI 반응·PDF 저장 상태를 불러올 때의 반복적인 새로 그리기/지연을 조사·개선한다.
- 확인 원인: 드라이버 로그아웃은 로컬 설정과 토큰을 먼저 지운 후 서버 revoke 응답을 최대 15초 기다리고 탐색기 Home pin/CFAPI SyncRoot를 해제했다. 서버가 느리거나 오프라인이면 제거된 계정 항목이 남았다. 현재 PC는 로컬 config에 profile 1개인데 현재 사용자 NAS SyncRoot가 2개였고, 남은 등록 하나는 config에 없는 계정이며 그 Provider 프로세스가 없었다. PDF는 주석 GET 성공 시 `markDirty(false)`가 부모 창 배열을 매번 새 객체로 만들고 부모의 `onDirtyChange` 함수도 렌더마다 바뀌어 주석 GET effect가 재실행될 수 있는 순환이 있었다.
- 수정: Agent 1.11.5는 로컬 등록/핀을 먼저 해제하고 Shell 부모 폴더·아이콘 갱신을 알린 후 나머지 계정 background를 복구한다. 서버 revoke는 그 뒤에 시도하며 네트워크 실패가 로컬 목록 제거를 막지 않는다. unregister 실패는 로그에 남긴다. Native 제어창은 config 제거만으로 완료를 표시하지 않고 SyncRoot 등록 소멸을 확인한다. Agent가 비정상 종료되면 긴급 로컬 로그아웃이 현재 계정의 config/선택된 Drive/등록된 root에서 정확한 대상 경로를 얻어 Home pin과 SyncRoot를 해제한다. 원본 로컬 폴더는 삭제하지 않는다. PDF 쪽은 동일한 dirty 값에는 창 배열을 그대로 유지하고 콜백을 안정화해 주석 불러오기 effect의 재시작 경로를 없앤다. Windows 설치 파일과 Agent 다운로드 버전을 1.11.5로 맞춘다.
- 현재 PC 보정: config에 없는 오래된 NAS SyncRoot 하나만 정확히 확인해 기존 Provider `unregister`로 해제했다. 종료 코드 0, NAS 등록 수 2→1, 해당 로컬 폴더는 그대로 보존됨을 확인했다. 현재 활성 profile/Provider는 변경하지 않았다.
- 검증/배포 경계: 신규 UI 무변경 상태 테스트, Agent/Setup 자체 테스트, deviceSyncSecurity 회귀, backend 전체 145건(137 pass·8 환경 skip), 프런트 production build와 PDF.js API/Worker gate가 통과했다. 실계정 계정 제거 클릭·Explorer 화면 즉시 소멸·실제 PDF 파일 장시간 렌더/네트워크 요청 횟수 비교는 아직 수행 전이며 현재 근거만으로 완전 검증을 주장하지 않는다. 기존 workbook의 한국어 문자열 및 `보류 작업` 시트명 손상이 다시 확인되어 복원 전까지 xlsx 자체 편집은 보류한다.
- 운영 반영/실화면 확인: `6451c9e`를 활성 원격 브랜치에 push하고 NAS 작업 트리를 fast-forward했다. 이전 웹 index와 Agent/Setup 바이너리는 권한 제한된 runtime-backups 하위에 보존했다. 프런트 빌드를 staging에서 웹 루트로 반영하고 index를 마지막에 교체했으며, 새 JS 번들의 staging/운영 SHA-256이 일치한다. PM2 `msp-backend` 재시작·저장 후 online, backend 루트/public NAS/새 bundle HTTP 200 확인. 기존 `/api/health`는 없는 경로라 404이며 장애 증거로 사용하지 않는다. Chrome에서 실제 `/users/dntdlzz/루트에서 정리됨/2026-09-20/머신러닝/Ch12_비지도학습.pdf`를 열어 33페이지 렌더, `저장됨` 상태, 재열기 시 `pdf-annotations` GET 1회, 브라우저 오류 로그 0건, 첫 페이지 시각 표시를 확인했다. 기존 최근 파일 항목은 이동 전 경로(`/루트에서 정리됨/...`)를 가리켜 파일 없음으로 열렸으므로 최근 파일 경로 갱신은 별도 후속 과제다.
- 잔여 검증/성능 경계: 현재 PC의 오래된 탐색기 등록은 2→1로 정리했으나 실제 다중 계정의 제거 클릭 직후 Explorer 좌측 항목 소멸까지 자동 UI 검증하지는 못했다. 이 PC에 설치된 Native Launcher는 아직 1.11.4이므로 새 1.11.5 Setup 실행 후 긴급 로그아웃 경로 검증이 필요하다. PDF는 33페이지를 동시에 렌더하는 구조여서 대형 문서에서 발생할 수 있는 렌더 지연·메모리 부담은 별도 가상화/성능 측정이 필요하다. 실제 사용자 체감 지연이 전혀 없다고 단정하지 않는다.

### 2026-09-20 로그인 실시간 상태 및 계정 경로 접근 기록 요청

- 요청: 모든 사용자의 실제 로그인 온라인/오프라인을 브라우저 종료 후 빠르게 반영하고 메모리·프로세스 효율을 유지한다. 그다음 타인이 계정 경로에 접근·변경·다운로드한 기록과 알림, 상단 접근 기록 UI, 타인 변경의 15일 복원, 드라이브 실시간 동기화까지 구현한다.
- 실시간 상태 원인/1차 수정: 인증 소켓 자체는 사용자별 온라인 판정에 쓰였으나 친구 목록은 열려 있는 동안 5초마다 전체 응답을 재조회했고 관리자 사용자 화면의 5초 반복 조회는 `users` 상태를 갱신하지 않았다. Socket.IO `membersChanged`를 최초 접속/마지막 종료에 바로 방송하고, 다중 탭 중 하나만 닫아도 온라인을 유지한다. 친구 화면은 이벤트 기반/30초 복구 폴링 및 오래된 응답 차단, 관리자 화면은 경량 `/api/users/presence`와 30초 전체 갱신으로 수정했다. 소켓 ping 10초/timeout 8초로 비정상 단절 감지 상한을 줄였다. 정상 브라우저 종료는 disconnect 이벤트 뒤 즉시 반영되지만 전원·망 장애는 최대 약 18초 감지 지연이 가능하며 물리적으로 0초 보장은 불가능하다.
- 현재 검증: 신규 다중 탭·오프라인 기록 테스트와 backend 전체 146건(138 pass, 8 환경 skip, 0 fail), 프런트 production build 성공. 실제 두 기기 종료·전원 단절 E2E와 운영 배포 후 사용자 화면 반영 시간은 후속 검증 필요.
- 운영 화면 확인 중 추가 수정: 관리자 `사용자 관리`의 사용자 표에는 `isOnline` 값이 와도 시각 표시가 전혀 없었다. 모바일 카드와 데스크톱 표의 이름 옆에 텍스트가 있는 온라인/오프라인 칩을 추가했다. 공개 운영 브라우저에서 이 누락을 재현했고 수정 후 프런트 production build가 다시 통과했다.
- 접근 기록 설계상 위험: 기존 `/activity`와 파일 버전은 접근 base 경로 단위이며 마스터/관리자가 다른 계정의 `/users/<계정>`에 접근해도 소유자별 기록이 자동 생성되지 않는다. 공개 공유 링크는 로그인 없는 다운로드를 허용하므로 다운로드한 실제 인물을 현재 구조만으로 식별할 수 없다. 로그인 강제 적용 범위는 사용자 선택 대기 중이다. 기존 30일 휴지통/버전 기록을 외부인 변경에 대한 정확한 15일 복원과 혼동하지 않는다. 변경 경로·파일별 권한/쿼터·상충 변경·동기화 재전파까지 검증하기 전 접근 기록/복원 UI를 완료로 표시하지 않는다.
- 워크북: canonical `docs/NAS_PROJECT_LOG.xlsx`의 시트 이름과 한국어 셀이 기존부터 치환 문자로 손상되어 있어 원본을 덮어쓰지 않았다. 이 항목은 릴레이에 기록하며 복구 가능한 원본 확보 후 Request_Archive/Patch_Log/Feature_Index/Relation_Map/보류 작업에 반영한다.
- 실시간 상태 운영 검증: `5fbbabe`와 `5e839a9`를 원격/NAS 활성 브랜치에 fast-forward했다. 이전 index를 제한된 backup에 남기고 새 빌드의 staging/운영 해시 일치, PM2 online/save, backend/public HTTP 200, 무인증 `/api/users/presence` 403을 확인했다. 공개 Chrome 로그인 세션의 관리자 `사용자 관리`에서 자기 계정이 `온라인`, 로그아웃 상태인 다른 계정은 `오프라인`으로 표시됨을 확인했다. 같은 계정의 두 번째 브라우저 탭을 연 뒤 첫 탭을 닫아도 남은 탭의 계정은 계속 `온라인`으로 표시됐고 브라우저 오류 0건이다. 마지막 탭 종료 후 타 계정 화면의 오프라인 전환과 비정상 단절 최대 감지시간은 아직 실제 두 계정 E2E로 측정하지 못했다. UI 확인으로 누락된 상태 칩을 추가한 것이 최종 번들 `main.ffa77e1f.js`에 포함됐다.
- 다음 안전 작업: 접근 기록의 정확한 소유자 UID/실제 개인 루트 매핑, 모든 읽기·변경·Drive Agent·공유 다운로드 경로의 감사 이벤트, 외부 변경 전 15일 보존 스냅샷/동시 변경 충돌/권한 재검증, 사용자 전용 조회·알림 UI를 구현/테스트해야 한다. 공개 링크의 익명 다운로더 실명 식별은 불가능하므로 새/기존 링크 로그인 요구 범위에 관한 사용자 응답을 기다린다. 기존 링크를 무단으로 로그인 필수로 바꾸지 않는다.
- 추가 회귀 수정: 관리자 사용자 화면의 30초 전체 갱신이 미저장 역할/할당량 편집을 덮는 문제를 발견했다. 최초 로드에서만 사용자 전체 행을 설정하고 이후 배경 조회는 가입 대기/용량을 갱신하며 경량 presence 응답만 기존 행에 병합한다. 오래된 presence 응답의 역전 적용도 요청 순번으로 차단했다.
- 효율/접근 기록 준비: 기존 개인 활동 로그 조회가 NDJSON 전체를 메모리에 올리던 것을 최대 4MiB 후방 읽기(최대 500개 반환)로 바꾸고 2,500건 로그의 최신순/한글 테스트를 추가했다. 계정 루트는 `/users/<loginId>`의 정확한 경계와 UID로만 판별하고 자기 계정은 외부인 이벤트에서 제외하며 심볼릭 링크가 계정 루트를 벗어나면 거부하는 순수 helper 및 테스트를 추가했다. 아직 실제 탐색/변경 요청에 연결하지 않았고, 활동 기록만 존재한다는 이유로 복원 가능하다고 표시하지 않는다.
- 위 준비 수정은 `c8a3f1b`로 push/NAS fast-forward했다. 백엔드 148건(140 pass/8 skip/0 fail), 프런트 production build, NAS Linux 핵심 3건 모두 통과했다. 이전 index 백업 후 새 번들 `main.c5ebf9a1.js`와 index를 해시 일치로 배포하고 PM2 재시작/save, 내부 HTTP/bundle 200, 공개 관리자 UI에서 자기 계정 온라인·타 계정 오프라인을 다시 확인했다. 이 단계의 외부인 접근 기록 helper는 아직 사용자 노출 기능이 아니다.
- 이어서 접근 기록 1차 구현: `/api/files`의 타인 계정 폴더 탐색을 UID/realpath로 검증한 후 소유자별 `.agent_versions/external-access.ndjson`에 append-only로 기록하고, 같은 폴더의 자동 재조회는 60초 내 중복 억제하되 명시적 탐색은 매번 기록하도록 했다. 첫 접근 알림은 사용자별 방으로 전송하고 동일 방문자·소유자 쌍은 15분 묶는다. 기존 `appendActivity`를 사용하는 파일 변동 중 소유자와 행위자가 다른 항목도 별도 기록한다. 소유자 전용 `/api/access-history`와 좌상단 접근 기록 아이콘/목록을 추가했으며, 정기 폴더 조회와 사용자 탐색의 헤더를 구분했다. 조회는 최신 최대 500건/최대 4MiB만 읽고 계정 메타는 mtime 변경 시에만 다시 읽는다. Windows backend 149건(141 pass/8 skip/0 fail), 프런트 build 성공; 아직 운영 배포/실사용 교차계정 UI 검증 전이다.
- 절대 완료로 표시하지 말 것: 접근 로그는 현재 기존 `appendActivity` 경로에 연결된 변동만 포착하므로 모든 노트·문서·Drive Agent·공유 링크·폴더/파일 전송을 망라하지 않는다. 새 접근 UI의 `restorable:false`는 의도적이다. 변경 전 바이트·폴더 트리의 15일 보존, 충돌 검증, 안전 복원 API/UI, 공개 링크 실명 정책, 드라이브 반영 E2E가 아직 없다. 기존 공개 링크의 권한은 바꾸지 않았다.
- 운영 1차 검증: `c117963` push/NAS ff, Linux 핵심 9건 통과, 새 `main.3d93e975.js` 해시 일치 배포, PM2 online, 내부 backend/bundle 200, 무인증 접근 기록 API 401. 실제 Chrome에서 좌상단 폴더 아이콘이 접근 기록 버튼으로 교체되고 빈 목록이 열리는 것을 확인했다. 마스터로 `/users/admin`과 `/users/admin/NOTE MANAGER`를 차례로 연 후 소유자 전용 기록 파일에 `/`와 `/NOTE MANAGER` 두 행이 남았다. admin 계정으로 알림 수신·자기 기록 UI를 보는 2계정 E2E는 아직 못했다.
- 운영 재점검 발견: 파일 관리자의 3초 자동 갱신 중 하나가 60초 중복 억제 시간이 지나자 관리자 폴더에 세 번째 허위 방문 행을 남겼다. 이를 막기 위해 `?t=` 자동 갱신은 접근 방문으로 기록하지 않고, 실제 폴더 이동과 최초 표시 요청만 `X-NAS-Navigation: 1`로 표시하도록 추가 수정했다. 클라이언트 힌트 기반 방문/배경 구분이므로 악의적 API 클라이언트의 완전한 감사 보증은 아니다. 완료 주장 전에 보안 모델과 통합 테스트를 보강해야 한다.
- 기존 공개 공유 다운로드는 요청 시작 전에 `downloadCount`와 로그를 증가시켜 실패/중단 요청도 성공으로 보이는 결함이 있었다. 정상 HTTP 응답이 `finish`된 뒤에만 카운트와 기존 공유 로그를 쓰도록 바꾸고, 200/206/404/500/조기 close 테스트를 추가했다. 프리뷰는 다운로드 수에 포함하지 않는다. 공유 링크의 익명 방문자 실명 식별/개인별 묶음은 사용자 정책 응답 전에는 구현하지 않았다. Windows 전체 테스트 150건(142 pass/8 skip/0 fail), 프런트 build 성공; 이 추가 수정은 아직 운영 반영 전이다.
- `922fbdf` 운영 반영: NAS Linux 공유 완료 조건 시험 통과, 빌드 `main.28848e32.js` staging/운영 SHA 일치, PM2 online, backend/bundle 200. 브라우저에서 관리자 개인 루트를 다시 열었고 새 탐색 이벤트 한 건이 남았다. 기존 3초 갱신에서 생긴 허위 중복 3건은 삭제/조작하지 않고 정정 사실을 릴레이에 남긴다. 새 배포 후 60초 이상 창을 열어두고 재조회한 결과 소유자 기록 행 수는 6건으로 유지되어 자동 갱신이 더 이상 방문으로 중복 기록되지 않았다.
- 즉시반영/부하 추가 수정: 기존 파일 관리자는 열린 폴더마다 3초 간격 전체 목록 조회를 했다. NAS 파일 변경 활동 후 관련 사용자 소켓 방에 최소 `files:changed` 이벤트를 보내고 프런트는 120ms로 묶어 보이는 폴더를 새로 읽는다. 주기적 조회는 30초 장애 복구용으로 늦췄다. 배경 조회 헤더는 접근 방문 기록에서 제외하고 수동 탐색 헤더는 매번 남긴다. NAS Drive Agent 삭제/충돌 파일 생성 활동 유형도 변경 신호 대상에 포함했다. 코드 시험 150건(142 pass/8 skip/0 fail), 프런트 production build 통과, 운영 반영/실제 타 계정·Windows Explorer 즉시 반영 검증은 아직 전이다.
- 최종 운영 반영/검증: `c6d35d8`를 원격/NAS 활성 브랜치에 ff했고 Linux 핵심 4건 통과. 이전 index 제한 백업 후 `main.ac59b430.js`를 로컬/staging/운영 SHA-256 일치로 반영하고 PM2 재시작·save했다. NAS backend/bundle와 공개 사이트 HTTP 200, Git 양쪽 clean. 공개 Chrome 최신 화면에서 파일 관리자 로딩과 접근 기록 버튼을 확인했고, 현재 번들에서 새 브라우저 오류는 관찰되지 않았다. PM2 재시작 직후 순간치가 아니라 안정화 후 이전 측정은 약 98.8MiB였으나, 변경 전후 장시간 메모리 프로파일은 아직 없어 '모든 동작 메모리 최적'이라고 단정하지 않는다.
- 완료 경계/다음 순서: (1) 사용자 요청대로 마지막 브라우저 탭 종료를 별도 계정 관찰자로 실제 재현하고 네트워크 단절 시간도 재야 한다. (2) 15일 이전 상태 보관과 외부인 변경별 충돌/쿼터/권한 검사 및 한 번 클릭 복원은 **미구현**이다. 현 활동 기록은 `restorable:false`라 복원 버튼을 의도적으로 노출하지 않았다. (3) Note/Office/Driver/공유/이동 등 모든 쓰기 경로를 누락 없이 감사·소유자 알림·즉시반영하도록 전수 연결해야 한다. (4) 공개 공유는 로그인하지 않은 다운로더의 실명을 알 수 없으므로 기존 링크와 새 링크의 로그인 요구 범위를 사용자에게 확인해야 하며, 현재는 기존 공유 권한을 바꾸지 않았다. (5) 서로 다른 사용자 브라우저와 Windows Explorer의 실시간 경로 반영 및 장시간 메모리/CPU 계측을 아직 하지 못했다. 릴레이는 실제 완료와 미완료를 분리한다.

### 2026-09-20 공유 다운로드의 로그인 정책·다운로더 상세 기록

- 사용자 결정: 새로 만드는 공유 링크는 다운로드 때 NAS 로그인을 요구한다. 기존 공개 링크는 권한을 유지하며 비로그인 이용자는 `익명`으로 기록한다. 다운로드 시각과 어떤 파일을 받았는지 표시한다. 로그인된 기존 링크 이용자는 실제 계정으로 기록한다.
- 구현: 새 공유에만 `downloadRequiresLogin=true`를 서버에서 고정한다. 기존 데이터에 이 필드가 없으면 공개 유지한다. 다운로드 4개 경로(단일 파일, 폴더 ZIP, 선택 파일, 선택 ZIP)는 유효한 현재 세션 JWT와 등록된 sessionId가 없으면 401로 차단한다. 미리보기·목록에는 새 로그인 조건을 적용하지 않는다. 완료된 2xx 응답만 다운로더 UID/이름, 시간, 파일 목록, ZIP 파일 수를 공유 로그에 남기고 소유자의 접근 기록에도 `share-downloaded`를 추가한다. 익명 요청은 동일 인물로 추정해 합치지 않는다. 공유 관리 UI는 다운로더별 펼침으로 시각·파일을 보여 주며 새 링크 페이지는 로그인 버튼을 표시한다.
- 효율/한계: ZIP 파일명은 이벤트당 앞의 200개만 공유 로그에 보존하고 전체 개수 및 잘림 여부를 명시한다. 200개 초과 ZIP의 전체 개별 파일명을 조회하는 별도 원장은 아직 없다. 소유자 접근 기록과 공유 로그의 장기 보존·페이지네이션, 다른 계정 실사용 E2E, 다운로드 소유자 알림/Drive 반영, 기존 미완료인 외부 변경 15일 복원은 후속 작업이다. 이 단계에서 완료라고 표시하지 않는다.
- 검증: Windows backend 전체 152건(144 pass/8 환경 skip/0 fail), 프런트 production build와 PDF.js 4.8.69 compatibility 통과. 로컬 pnpm의 중복 ESLint plugin 경로 충돌은 기존 방식 `DISABLE_ESLINT_PLUGIN=true`로 빌드했다. 기존 `docs/NAS_PROJECT_LOG.xlsx`의 제어 시트부터 한글이 이미 깨져 있어 spreadsheet 안전 지침에 따라 덮어쓰지 않았으며 복구 후 시트 반영이 필요하다.
- 운영 반영: 기능 commit `5a11c35`를 원격/NAS 활성 브랜치에 fast-forward했다. NAS Linux의 공유 정책·완료 조건 시험 3/3 및 `node --check` 통과. 검증된 Windows build `main.d507d768.js`를 별도 staging에서 운영 static 경로로 복사하고 이전 index를 제한 백업한 뒤 index를 마지막에 교체했다. 번들 로컬/staging/운영 SHA-256 일치, NAS backend·bundle 및 공개 사이트·bundle 모두 HTTP 200, PM2 `msp-backend` online/save, `ssh`·`tailscaled`·`nginx`·`docker`·`pm2-root`·`cloudflared` active, NAS Git clean이다. 무효 공유 token은 404. 두 실제 사용자 또는 새 로그인 필수 링크의 브라우저 다운로드 E2E는 아직 수행하지 않았고, 200개 초과 ZIP 파일명 전수 기록은 후속 과제다.
- 후속 검증: 소유자 접근 기록의 단일 대상 ZIP 파일 수를 바로잡아 `45444f5`를 원격/NAS에 ff하고 PM2 재로드·저장, backend/public 200과 양쪽 Git clean을 재확인했다. 실제 Chrome NAS 화면을 새로고침한 뒤 `공유 링크 관리` 창이 오류 없이 열림과 콘솔 오류 0건을 확인했다. 현재 로그인된 시험 계정에는 공유 링크가 0개라 실제 다운로더별 펼침·로그인 유도 화면의 실사용 E2E는 확인하지 못했다. 시험 링크를 임의 생성하지 않았다.

### 2026-09-20 접근 기록 버튼 위치 교정

- 사용자 정정: 기존 파일 관리자 아이콘은 없애거나 기능을 바꾸지 않고 그대로 둔다. 접근 기록 아이콘은 상단 오른쪽의 파일 관리자 아이콘과 설정 아이콘 **사이**에 별도 버튼으로 배치한다.
- 원인/수정: 기존 구현은 접근 기록 아이콘을 왼쪽 NAS 로고 옆에 배치해 사용자가 지정한 위치와 달랐다. `TopBar.js`에서 왼쪽 아이콘을 제거하고 오른쪽 `파일 관리자 → 접근 기록 → 설정` 순서로 옮겼다. 파일 관리자와 설정의 클릭 동작은 변경하지 않았다. UI contract verifier에 이 순서 회귀 검사를 추가했다.
- 검증/경계: 로컬 UI contract 통과, 프런트 production build 및 PDF.js 4.8.69 호환성 검사 통과. 기존 workbook 제어 시트의 한국어가 손상되어 이번에도 `docs/NAS_PROJECT_LOG.xlsx`를 덮어쓰지 않았다. 운영 배포와 실제 화면 확인 결과는 이어서 기록한다.
- 운영·시각 검증: 기능 commit `c0cb52b`를 원격/NAS 활성 브랜치에 fast-forward하고, 로컬 빌드 `main.1eb35207.js`를 staging으로 전송해 SHA-256 일치 확인 후 기존 index를 제한 백업하고 static 먼저/index 마지막 순서로 배포했다. NAS backend HTTP 200, Git clean. 로그인된 실제 Chrome 화면을 새로고침해 오른쪽의 폴더(파일 관리자) → 시계(접근 기록) → 톱니(설정) 아이콘 순서를 스크린샷과 접근성 트리로 확인했다. 새 아이콘 클릭 시 `내 저장공간 접근 기록` 창이 열리고 브라우저 오류 로그는 0건이었다. 기존 파일 관리자와 설정의 기능 코드는 변경하지 않았다.

### 2026-09-20 현재 NAS AI 작업 가능 범위 질문

- 사용자 질문: `ai 작업은 어느정도 가능하니?` 이번 요청은 상태 설명이며 AI 도구 실행, 모델 호출, 파일 변경을 요청하지 않았다.
- 확인: 공개 운영 `/api/ai/status`는 provider `openai`, model `gpt-4.1-mini`, enabled/configured true, toolCount 102, surfaceCount 13을 반환했다. NAS 활성 commit `bcbb6d3`, PM2 `msp-backend` online. 실제 `aiCapabilityCatalog.js`와 `aiAgentRuntime.js`에서 파일·검색·문서 생성/변환·노트·Python/JavaScript 격리 실행·친구·채팅·공유·장치·회의·계정·관리 영역 도구와 작업별 승인 위험 등급을 확인했다.
- 정확한 경계: 읽기 도구와 변경 도구가 섞인 102개 도구 수는 모든 사용자 요청의 E2E 성공률이 아니다. 일반 변경은 현재 승인 모드에 따르고, compute/critical은 `auto_all`에서도 개별 승인이 필요하다. 계정 생성/삭제, 비밀번호/비밀, 영구 삭제, 바이너리 업다운로드, Driver 내부 프로토콜, 실시간 통화 미디어, 임의 코드 패치/명령 실행은 AI에 위임하지 않는다. 과거 대표 실모델 테스트는 전체 기능 검증이 아니며 복잡한 다중 턴/전송/외부 사용자 작업은 개별 실사용 검증이 필요하다.
- 검증/다음: 이번 확인에 유료 AI 모델 호출 0회, 사용자 파일 변경 0건. 기존 workbook의 한글 문자열 손상은 그대로라 안전을 위해 미수정. 다음 안전 작업은 사용자가 원하는 대표 요청을 정해 현재 계정의 실제 승인·실행·결과 확인까지 별도 시험하는 것이다.

### 2026-09-20 AI 요청 시뮬레이션과 안전 경계 보강

- 사용자 요청: 모든 요청의 성공을 보장할 수 있도록 AI 에이전트의 전체 시뮬레이션, 문제 해결, 구현을 진행해 달라는 요청. 무한한 자연어/외부 장애에 대한 100% 보장은 불가능하므로 지원 범위 내 성공, 미지원·모호·실패 시 안전하고 사실에 맞는 응답을 검증 기준으로 삼았다.
- 확인/재현: 기존 102개 도구/13개 제품 영역 catalog와 57개 변경 도구의 질문 행렬을 확인했다. 미완성 작업 후 짧은 금지문, 새 명령, 조회 요청이 이전 변경 권한을 이어받을 수 있었고, 문서 형식만 답한 후속 요청이 별도 Office 생성으로 분류될 수 있었다. 승인 카드가 없는데 승인하라는 허위 응답 차단은 있었지만, 실제 변경 도구가 성공하지 않았는데 모델이 완료했다고 말하는 경우는 차단하지 않았다.
- 수정: 미완성 작업의 권한 승계를 취소·금지·조회·과거 질문·무관 새 명령에서 차단하고, 유효 시간 내 간단한 동의/대상/문서 형식·위치 보충만 이어지도록 좁혔다. 원래 요청에 대상자가 이미 있으면 다른 대상에게 보내 달라는 문장을 묵시 승계하지 않는다. 직접 변경 작업을 허가한 요청에서 모델이 완료를 주장하면 허가된 변경 도구 전부의 실제 completed 이벤트를 요구하고, 없으면 일부 실행 가능성을 알리며 완료 주장을 거둔다.
- 검증: 57개 변경 도구 각각에 대해 미완성 대화의 취소·금지·무관 명령 시뮬레이션을 추가했다. 전체 Windows backend 155건(147 pass, 8 환경 skip, 0 fail), 변경 파일 Node 구문 검사와 git diff --check 통과. 유료 OpenAI 모델 호출 0회, 실제 사용자 파일·채팅·외부 계정에 대한 시험 변경 0건.
- 남은 경계: 이는 결정적 코드/모의 테스트이며 모든 자연어, 사용자 승인, 사용자별 권한, 실서비스 도구 102종의 실제 E2E 성공 보증이 아니다. 복합 요청의 부분 성공/재시도, 모델의 완곡한 허위 완료 표현, 브라우저·PC 별 UI와 서비스 장애 복구는 실제 격리 시험이 더 필요하다. 기존 canonical xlsx의 README 및 제어 시트가 replacement 문자로 이미 손상돼 있어 안전하게 덮어쓰지 않았고, 복원 후 Request_Archive/Patch_Log/AI 관련 시트에 반영해야 한다.
- 운영 반영: `b65c752`를 GitHub와 NAS 활성 브랜치에 fast-forward했다. NAS Linux AI 핵심 25건 통과, 변경 JavaScript 구문 검사 통과, PM2 reload/save 후 online, NAS Git clean, 내부 `/api/ai/status`와 공개 사이트 모두 HTTP 200. reload 직후 1회 HTTP 연결 실패는 프로세스 시작 전 순간 상태였고 재시도 시 200/online을 확인했다. PM2 로그의 기존 Office proxy socket hang up 및 이동된 PDF 경로 ENOENT는 이번 AI 변경과 무관한 별도 현상으로 원인을 확인하지 않았으며 이 요청에서 수정하지 않았다.

### 2026-09-20 AI 사진 열거·ZIP 다운로드·PC/NAS 첨부·비중첩 사이드바

- 사용자 요청: 예컨대 자바 시험 관련 문서들을 찾아 ZIP으로 다운로드하고 자기 경로의 모든 사진 이름을 열거하는 에이전트 동작, PC/NAS의 사진·파일 붙여넣기·첨부 버튼·드래그, AI 사이드바가 바탕화면을 덮거나 클릭 시 닫히지 않고 작업 공간을 밀어내는 배치를 원함. 모든 무한한 자연어 요청의 성공 보장은 불가능하며 지원 범위·미확인/일부 결과를 명시해야 한다.
- 구현: 계정 경계·숨김/민감 파일 제외·항목/용량 제한·원본 재검증을 거치는 ZIP 승인/다운로드 흐름과 사진 경로 열거 도구(페이지, 완료 여부, 스캔/접근 실패 표시)를 추가했다. AI 패널을 메인 영역과 flex 병렬로 배치하고 NAS 선택·드래그, PC 선택·붙여넣기·드래그를 추가했다. 최대 3개/합계 320KB의 지원 이미지·PDF·Office·UTF-8 텍스트/코드 본문만 모델 입력에 포함한다. NAS 폴더, 미지원 형식, 제한 초과 파일은 경로 정보만 전달하고 본문을 읽었다고 주장하지 않도록 했다. ZIP은 승인 후 별도 다운로드하며 만료/변경된 원본이면 중단한다.
- 검증 진행: Windows backend 전체 158건(150 pass, 8 환경 skip, 0 fail), 프런트 production build 및 PDF.js 호환성 검사 통과. 유료 모델 호출과 실계정 ZIP 다운로드 E2E는 아직 안 했다. 관련 문서를 의미상 빠짐없이 찾는 것, 스캔 상한 밖 파일, 큰 파일/HEIC 등의 모델 직접 분석은 아직 보장되지 않는다. 기존 workbook 한국어 문자열 손상 때문에 `docs/NAS_PROJECT_LOG.xlsx`는 복구 전까지 보존한다. 배포와 실제 화면 확인 결과는 후속 항목으로 기록한다.
- 최초 운영 반영: `a0e1507`을 GitHub와 NAS 활성 브랜치에 fast-forward했다. NAS 신규 핵심 테스트 7건 통과, 로컬 build `main.c9868676.js`와 index의 staging/운영 SHA-256 일치, PM2 reload/save 후 online, 내부 AI status·번들 및 공개 HTTPS 200, AI toolCount 104, NAS Git clean을 확인했다. Windows 화면 제어는 현재 브라우저 URL을 정책상 확실히 판별하지 못해 도구가 중단했으므로 실제 화면 조작 검증을 완료했다고 주장하지 않는다.

### 2026-09-20 AI 첨부·사진 조회·ZIP 배포 후 보안/오류 감사

- 사용자 요청: 앞선 AI 기능 전체의 오류·보안 문제를 검토하고 마무리해 달라는 요청. 기존 변경 `a0e1507`, 계정 경계, 승인 시점·다운로드 시점, 저장 상태, 사진 조회, 파일 드래그/첨부를 다시 확인했다.
- 확인/수정: ZIP 승인 당시의 파일 목록을 실행 시점에 재계산한 목록과 완전히 비교하여 새 파일·변경 파일이 승인 없이 포함되지 않도록 했다. ZIP 내부 이름의 Windows 경로 문자·`..`·역슬래시를 거절하고 기록된 manifest도 다시 검증한다. 다운로드와 NAS 첨부는 열린 파일 descriptor의 크기·수정 시각·Linux `/proc/self/fd` 실제 경로를 검증해 경로 교체 경쟁을 줄였다. AI 파일 목록/검색은 숨김·민감 이름과 symlink를 제외한다. ZIP 성공 시 타 계정 소유자별 접근 기록/알림, 타 계정 파일을 AI에 첨부해 읽을 때 접근 기록/알림을 추가했다. UI는 첨부 초과 개수를 조용히 버리지 않고 오류를 알리며, 연속 첨부 상태 경합과 폴더·제한 초과 항목의 본문 미전송 안내를 바로잡았다.
- 검증 진행: Windows backend 전체 158건(150 pass, 8 환경 skip, 0 fail), 변경 JS 구문 검사, frontend production build 및 PDF.js gate 통과. Linux 고유 ZIP 파일명 회귀, 실제 인증 세션의 첨부→모델→승인→다운로드, 타 계정 알림, 중간 파일 변경/전원 중단 시 다운로드, 브라우저/Windows 파일 드래그 E2E는 아직 확인 전이다. 모델 유료 호출과 실제 사용자 데이터 변경은 하지 않았다.
- 잔여 위험: 기존 AI의 일반 `list_files`/`search_files`/`read_text_file`로 마스터/관리자가 타 계정 경로를 조회하는 동작은 소유자 알림 원장과 완전히 통합되지 않았다. 새 ZIP과 직접 첨부는 보강했지만 전체 AI 읽기 경로의 접근 기록/알림은 별도 통합 검증이 필요하다. 동시 수정 중 ZIP 바이트 일관성은 파일 descriptor 고정과 사전 검사로 완화했으나 전체 파일 스냅샷을 만들지는 않는다. 의미 검색의 전수성·모든 자연어 요청 성공은 보장 불가. 손상된 workbook은 원본 보존하고 업데이트하지 않았다.
- Linux 회귀 테스트 교정: 첫 감사 커밋 `d58b1a0`의 ZIP 역슬래시 이름 테스트가 Linux에서 종료코드 14로 실패했다. 테스트가 자식 `node -e` 스크립트를 템플릿 문자열로 생성하며 역슬래시가 두 번 파싱되어 검증하려던 실제 파일명이 달라진 것이 원인이다. 파일명에 `String.fromCharCode(92)`로 역슬래시를 생성하도록 테스트를 교정했다. 교정 테스트 재실행·배포 확인 전까지 Linux 통과로 기록하지 않는다.
- 추가 교정: `3c6c870`에서도 종료코드 14가 반복되어 테스트 대상 파일명이 `..`으로 시작해 기존 숨김 파일 제외 규칙에 의해 정상적으로 건너뛰어진 점을 확인했다. 첫 진단의 이스케이프 설명만으로는 원인을 다 설명하지 못했으며, 보이는 이름 안에 역슬래시와 `..`이 들어가도록 바꿔 실제 ZIP 이름 검증 분기를 시험한다.
- 최종 운영 검증: `25e9d52`까지 GitHub/NAS 활성 브랜치에 fast-forward했고 Linux 핵심 ZIP·첨부·소유자 접근 테스트 6/6, NAS backend 전체 158건 중 152 pass/6 환경 skip/0 fail을 확인했다. 로컬 build `main.6989ef11.js`와 index의 staging/운영 SHA-256이 각각 일치하고 PM2 reload/save 후 online이다. 내부 AI status·새 JS bundle·공개 HTTPS는 200, 비로그인 ZIP 다운로드는 401, toolCount 104, NAS checkout clean을 확인했다. 운영 로그인 세션에서 PC/NAS 첨부→실제 유료 모델→승인→ZIP 저장, 다른 계정 알림, 브라우저 드래그·레이아웃은 직접 재현하지 못했다. 다음 안전 작업은 별도 테스트 계정/샘플 파일을 사용한 이 E2E와 기존 AI 조회 도구의 외부 소유자 접근 기록 통합이다.

### 2026-10-02 AI 휴지통 복구 진실성·번호 선택 및 패널 토글/상단바 분리

- 사용자 요청: AI가 삭제 파일 복구 대상을 물을 때 번호 목록으로 쉽게 선택하게 하고, 실제 복원 없이 복원되었다고 말한 문제를 막으며, 상단 AI 버튼을 다시 누르면 패널이 닫히도록 하고 AI 패널이 고정 상단바를 가리거나 침범하지 않게 한다. 사용자가 대화에서 제공한 인증정보는 사용·기록·Git 저장하지 않았다.
- 실제 원인: 해당 계정의 AI 기록에는 여러 삭제 파일을 복원했다고 답한 뒤 다시 확인해 실제 복원이 안 됐다고 인정한 대화가 있었고, 계정 AI 저장소에는 실행 action 기록 자체가 없었다. 사용자 문장 `오늘 삭제한거 전부 되돌려줄래`의 `줄래` 종결형을 실행 의도 정규식이 인식하지 못해 `restore_trash_item` 권한이 생성되지 않은 것이 직접 원인이다. 완료 진술 검증도 `복원했습니다`만 잡고 `복원되었습니다`·`복구했습니다`·`되돌렸습니다`를 놓쳤다. UI는 AI 버튼이 항상 open=true만 설정했고, 48px 고정 상단바 여백이 main에만 있어 우측 패널 상단은 별도 보호를 받지 못했다.
- 수정: `줄래` 계열 실행 요청을 명시적 실행 의도로 포함하고 복구 도구 회귀 질문을 추가했다. 복구 도구 실행 기록이 없으면 복원·복구·되돌림 완료 진술을 서버 정책에서 차단한다. 여러 휴지통 후보를 다시 물을 때 파일명·원래 위치·삭제 시간을 포함한 1번부터의 결정적 목록을 만들며 내부 trash ID는 노출하지 않는다. 시스템 지침에는 번호 답변 시 최신 휴지통을 재조회해 같은 정렬의 실제 ID를 확인하고, `전부/모두` 요청은 각 대상을 실제 복원 도구로 처리하도록 명시했다. AI 상단 버튼은 open 상태를 전달받는 토글로 바꾸고 `aria-pressed`와 동적 열기/닫기 설명을 제공한다. 고정 상단바용 48px spacer를 main과 AI 패널의 공통 부모로 옮겨 패널 전체가 상단바 아래에서만 렌더링되도록 했다.
- 검증: Windows backend 전체 160건 중 152 pass·8 환경 skip·0 fail, 휴지통 번호 목록에서 내부 ID 미노출 및 세 종류 허위 완료 문구 차단 회귀 통과. frontend production build와 react-pdf 9.2.1/PDF.js API+Worker 4.8.69 gate, window manager·UI contract·PDF editor verifier가 모두 통과했다. 첫 build는 기존 pnpm/npm 이중 ESLint plugin 경로 충돌로 실패했고 소스 오류가 아님을 확인한 뒤 `DISABLE_ESLINT_PLUGIN=true`로 기존 배포 방식의 production build를 성공시켰다.
- 기록·운영 결과: `docs/NAS_PROJECT_LOG.xlsx`는 기존 한국어 문자열과 시트명이 손상된 상태라 무관 셀 추가 손상을 피하기 위해 이번에도 수정하지 않고 이 릴레이에 원문·원인·해결·검증을 보존한다. 커밋 `a73504a`를 GitHub와 NAS 활성 브랜치에 clean fast-forward하고, 검증된 Windows build `main.aad9f78a.js`를 staging/운영 SHA-256 일치 상태로 `/var/www/html`에 index 마지막 순서로 배포했다. Linux 핵심 복구·의도·정책 15/15와 JS 구문 검사가 통과했다. PM2 `msp-backend` online/save, 필수 서비스 6개 active, 내부 3030·공개 HTTPS·새 bundle 200, 무인증 AI history 401이다. 로그인된 실제 Chrome에서 AI 버튼을 열기→닫기→다시 열기 했고 `aria-pressed`와 동적 설명이 매번 바뀌며 패널 머리글이 고정 상단바 아래에서 시작하는 화면을 확인했다. 실제 AI 조회에서 삭제된 네 파일이 1~4 번호 목록과 `전부/모두` 안내로 표시됐다. 테스트 계정의 기존 일일 상한 50,000은 이미 사용량 92,929보다 낮아 요청이 차단되어, 사용자가 앞서 허용한 테스트 비용 범위 안에서 120,000으로만 조정한 뒤 조회를 완료했다. 기존 휴지통 파일은 실제 복원하지 않았다. 샘플 생성→휴지통→AI 복원→원래 위치 확인은 사용자 기존 파일을 건드리지 않기 위해 자동 회귀의 실제 restore 경로 검증으로 대체했으며, 운영 UI에서 실제 승인 복원 E2E는 향후 격리 샘플로 확인할 수 있다.

### 2026-10-02 AI 공통 선택 프레임

- 사용자 요청: 삭제 파일 복구뿐 아니라 AI가 제시하는 모든 선택 가능한 후보 목록에 사용자 친화적인 공통 UI와 텍스트 선택 방식을 기본 제공한다.
- 원인/설계: 기존 서버 정책은 휴지통만 번호 문자열로 다시 만들었고 프런트는 모든 AI 응답을 일반 텍스트 한 덩어리로 표시했다. 서버가 실제 조회 도구 결과에서만 선택 프레임을 생성하도록 분리하고 파일·검색·사진·버전·최근/즐겨찾기·친구/사용자·대화·알림·노트북/노트·연동 PC·사용자 관리·공유 링크·공개 회의 후보에 공통 구조를 적용했다. 프레임에는 순번·표시 이름·안전한 구분 정보만 저장하며 UID, trash ID, token 같은 내부 식별자는 넣지 않는다. 최대 50개로 제한하고 원래 총개수와 축약 안내를 보존한다.
- UI/안전 동작: 각 후보를 키보드 접근 가능한 카드로 표시하고 복수 선택 후 `선택 보내기`를 눌러야 대화 답변이 전송된다. 카드 클릭 자체로 삭제·복원·전송 같은 변경을 실행하지 않는다. 전체 선택이 안전하게 정의된 휴지통/삭제 노트에는 별도 `전부 선택`을 제공한다. 화면이 없는 클라이언트나 직접 입력을 위해 번호 목록 텍스트도 유지하고, 번호 후속 답변은 최신 목록을 다시 조회·대조하도록 AI 지침을 확장했다. 저장되는 메시지의 프레임도 서버에서 길이·필드·항목 수를 다시 정규화한다.
- 현재 검증: 최종 Windows backend 전체 162건 중 154 pass·8 환경 skip·0 fail, 관련 선택 정책 12/12 통과. 내부 식별자 미노출·휴지통/파일/사용자/노트 프레임과 목록 중복 방지 회귀가 포함된다. 프런트 production build `main.2de4d347.js`, UI contract 121개 소스 및 react-pdf 9.2.1/PDF.js 4.8.69 호환성 검사가 통과했다. 기존 `docs/NAS_PROJECT_LOG.xlsx`는 손상 상태라 복구 전까지 덮어쓰지 않는다.
- 1차 운영 화면에서 카드 4개, 복수 선택 상태, 명시적 전송 버튼 활성화, 내부 ID 미표시와 브라우저 오류 0건을 확인했다. 모델이 쓴 목록과 서버 안전 목록이 중복 표시되는 현상을 발견해 선택 질문의 본문을 서버 목록 하나로 정규화하도록 후속 수정했다. `실제 복원은 하지 마`라는 조회 전용 요청 뒤에 선택만 전송한 진단은 수행할 변경 문맥이 없어 모델이 기능 확인 도구를 반복하다 호출 한도에서 안전 실패했으며 파일 복원 action은 생성·실행되지 않았다. 첫 NAS Linux 명령은 존재하지 않는 `aiAgentStore.test.js`를 포함해 즉시 실패했고, 실제 존재하는 두 시험 파일로 바로 교정해 12/12 통과했다.
- 운영 반영: 기능 `a31c2a0`과 중복 정규화 `45f5041`을 GitHub/NAS 활성 브랜치에 clean fast-forward했다. 검증된 빌드를 staging에 풀어 static 먼저/index 마지막 순서로 배포했고 `main.2de4d347.js`의 로컬/staging/운영 SHA-256이 일치한다. PM2 restart/save 후 online, 필수 서비스 6개 active, 내부 AI status·공개 HTTPS·공개 bundle 200, 무인증 AI history 401을 확인했다. PM2 재시작 직후 첫 HTTP 검사는 시작 전 순간이라 000이었고 안정화 뒤 200을 확인했다. 실화면에서 첫 카드 선택 후 `1개 선택 보내기`가 활성화되고 선택 문장이 대화에 전달되는 것까지 확인했다. 후속 정상 변경 문맥 재시험은 테스트 계정이 설정된 120,000 일일 토큰 한도에 도달해 중단했으며 사용자 허용 비용을 임의로 더 늘리지 않았다. 기존 휴지통 항목은 그대로이고 승인/복원 action은 만들거나 실행하지 않았다.

### 2026-10-02 현재 계정 AI 테스트 한도 조정

- 사용자 결정: 현재 로그인 계정을 AI 테스트 계정으로 취급하고 하루 API 비용을 약 1,000원 수준으로 제한한다.
- 적용: `gpt-4.1-mini` 공식 표준 단가 중 가장 비싼 출력 $1.60/100만 토큰과 당시 약 1달러=1,358원 환율을 기준으로, 전부 출력이어도 약 978원인 `450,000 tokens/day`를 계정별 AI 설정에 저장했다. 실제 입력 중심 사용 비용은 더 낮을 수 있으며, 이는 OpenAI 결제 금액을 직접 차단하는 예산 기능이 아니라 NAS가 기록한 입력+출력 토큰 합계의 선제 차단선이다. 별도 유료 도구 호출·환율·세금은 이 계산에 포함되지 않는다.
- 검증: AI 설정을 다시 열어 `450000` 저장값과 당일 누적 `101,783 tokens / 8 requests`가 유지됨을 확인했다. 기존 사용량은 초기화하지 않았고 승인 방식 및 다른 계정 설정은 변경하지 않았다. 비밀번호·API 키는 읽거나 기록하지 않았다.

### 2026-10-02 AI 토큰 급증 원인 진단

- 사용자 질문: 몇 번 대화하지 않았는데 토큰 사용량이 큰 것이 에이전트 효율 문제인지 확인한다.
- 실제 수치: 현재 테스트 계정의 서버 원장은 당일 `168,608 total = 167,411 input + 1,197 output`, 9 requests다. 설정 화면에서 직전에 확인한 값은 `101,783 / 8 requests`였으므로 마지막 검증 요청 1회가 실패까지 포함해 `66,825 tokens`를 추가 소비했다. UI는 실패 후 최신 사용량을 다시 불러오지 않아 101,783으로 남아 있었고 서버 원장이 최신값이다.
- 원인: 한 사용자 요청 안에서 모델이 도구를 호출하면 Responses API를 최대 6턴/8도구까지 다시 호출한다. 매 턴마다 system prompt, 최근 8개 메시지(각 최대 1,200자), 선택된 도구 schema, 앞선 모델 출력과 도구 결과가 누적 input으로 다시 전달되며 각 API 응답의 usage를 합산한다. `get_agent_capabilities`가 모든 요청에 기본 포함되어 있고 이번 선택 후속 요청에서 같은 기능 확인 도구가 반복되어 호출 상한까지 진행한 것이 급증의 직접 원인이다. 출력은 1,197로 작고 거의 전부가 반복 입력이다.
- 비용 해석/후속: 캐시 할인을 무시한 공식 표준 단가 상한 계산도 현재 누적 약 `$0.0689`, 당시 환율로 약 94원이며 토큰 숫자 자체가 1,000원 비용을 뜻하지 않는다. 그래도 실패 요청 한 번이 66,825토큰을 쓴 것은 비효율 결함이다. 이번 턴은 진단만 했으며 코드 변경은 하지 않았다. 후속 수정은 기능 질문에서만 capability 도구를 노출하고, 같은 읽기 도구 반복 호출 차단, 요청별 입력/출력/캐시 토큰 기록, 실패 후 usage UI 즉시 갱신을 포함해야 한다.

### 2026-10-02 AI 반복 호출·한도 실패 방지

- 사용자 요청: 같은 도구 반복과 토큰 한도 때문에 에이전트 요청이 실패하는 일이 없도록 원인을 실제 제어 로직에서 차단한다. 외부 API·네트워크·서버 중단까지 절대 실패하지 않는다고 약속할 수는 없으므로, 이번 수정의 보장 범위는 관찰된 반복 호출·요청 예산 소진을 비용 폭증이나 허위 완료 없이 안전 종료하는 것이다.
- 수정: `get_agent_capabilities`를 모든 요청에 기본 노출하지 않고 사용자가 AI 지원 범위를 직접 물을 때만 선택한다. 같은 읽기 도구와 같은 인자 조합은 첫 실행 결과를 한 번 재사용하고 세 번째 요청에서 모델 호출을 더 하지 않은 채 안전 종료한다. 에이전트 최대 턴에 도달해도 429 예외로 끝내지 않고, 실제 완료되지 않은 변경을 완료했다고 주장하지 않는 결정적 안내를 반환한다. 당일 남은 토큰을 요청 전체 누적 예산으로 전달해 다음 모델 턴 전 예산을 확인한다. 시스템 지침에도 동일 읽기 재호출 금지와 capability 도구 사용 조건을 추가했다.
- 사용량·효율: OpenAI 응답의 cached input 토큰을 별도 누적하고, 실패 응답에도 최신 서버 usage를 포함하며 프런트가 즉시 반영하게 했다. 일반 대화 문맥은 최근 8개×1,200자에서 6개×800자로 줄였다. 일일 토큰 총량 계산은 안전한 상한 유지를 위해 cached input도 전체 input/total에 포함하고, 별도 필드만 추가한다.
- 검증 완료: 동일 읽기 반복은 API 3회에서 중단되고 실제 플랫폼 조회는 1회만 실행되는 회귀, 요청 예산 도달 시 추가 모델 호출 없는 종료, 기능 질문에서만 capability 도구가 노출되는 회귀를 추가했다. 신규 집중 테스트 17/17, 최종 Windows backend 전체 165건 중 157 pass·8 환경 skip·0 fail, 프런트 production build `main.1d7d4a8a.js`, UI contract 121개 소스, PDF.js 9.2.1/API+Worker 4.8.69, window manager, PDF editor, 변경 backend 구문 및 diff 검사가 통과했다. window/PDF 검증기는 처음 저장소 루트에서 실행해 Babel preset 탐색이 실패했으나 프런트 작업 디렉터리에서 재실행해 정상 통과했으며 소스 결함은 아니었다. 첫 전체 backend 실행은 기존 도구 선택 테스트가 인사에도 capability 도구가 있어야 한다는 이전 정책을 기대해 1건 실패했으며, 새 최소 노출 정책에 맞게 기대값을 빈 도구 목록으로 교정했다.
- 배포·실사용 검증: 코드 커밋 `f174503`을 원격 브랜치와 NAS 작업 트리에 fast-forward하고 `msp-backend`를 재시작·저장했다. NAS Linux 집중 테스트 23/23, `ssh`·`tailscaled`·`nginx`·`docker`·`pm2-root`·`cloudflared` active, 내부 `127.0.0.1:3030`·공개 HTTPS·배포 JS 모두 HTTP 200을 확인했다. 배포 JS `main.1d7d4a8a.js`의 로컬·스테이징·운영 SHA-256은 모두 `11A806343D2B609CC9BBE638A59D2F81BEC483ABD4826AB0866C39C140ECCB19`로 일치했다.
- 운영 UI 회귀: 실제 로그인 화면에서 `삭제한 파일 복구 후보를 선택 가능한 목록으로 보여줘. 실제 복원은 하지 마.`를 실행해 4개 후보가 공통 선택 UI로 표시되고 `최근 실제 작업 1/1개 완료`로 정상 종료되는 것을 확인했다. 파일 복원이나 변경 승인은 실행되지 않았다. 사용량은 요청 전 `168,608토큰·9회`에서 요청 후 `173,800토큰·10회`로 증가해 실제 1회 요청 증분은 5,192토큰이었다. 브라우저 콘솔 error 로그는 0건이었다. 외부 OpenAI 장애·네트워크 단절·NAS 전원 중단은 제거할 수 없지만, 관찰된 동일 조회 무한 반복과 그로 인한 비용 폭증·429 실패는 이제 제한 내에서 안전 종료된다.

### 2026-10-02 AI 에이전트 자동 숨김 상단바

- 사용자 요청: AI 에이전트 상단바가 너무 두꺼우므로 평소에는 숨기고 패널 상단에 마우스를 정확히 올렸을 때 나타나며, 벗어나면 사라지도록 동작 범위를 안전하게 설정한다.
- 구현: 기존 52px 고정 헤더를 대화 레이아웃 흐름에서 제거하고 overlay로 바꿨다. AI 패널 최상단 8px 너비 전체만 reveal target으로 두고, 헤더 자체 hover와 키보드 `focus-visible` 동안 표시한다. 설정이 열려 있을 때만 `data-pinned=true`로 유지해 설정 영역으로 포인터를 내려도 헤더가 닫히지 않게 했다. 설정 종료 후 단순 마우스 클릭 포커스는 표시 조건에서 제외해 포인터가 벗어나면 즉시 다시 숨긴다. 감지 띠는 AI 패널 내부에만 있어 파일 작업공간의 클릭·드래그를 가로채지 않는다.
- 회귀 방지: `verify-ui-contract.mjs`에 8px reveal target, hover·키보드 표시, 설정 pinning, 기본 off-screen transform 계약을 추가했다. UI contract 121개 소스, production build, react-pdf 9.2.1/PDF.js API+Worker 4.8.69 검사를 통과했다. 이 체크아웃의 npm·pnpm ESLint plugin 경로 중복으로 일반 build 명령은 플러그인 충돌을 냈으나, ESLint webpack plugin만 분리한 동일 production compile은 성공했고 변경 계약은 별도 verifier로 통과했다.
- 배포: 코드 커밋 `65cdf9c`, 마우스 포커스 잔류 교정 `b73323f`를 원격 브랜치와 NAS 작업 트리에 fast-forward했다. 운영 번들은 `main.f2494265.js`이며 로컬·스테이징·운영 SHA-256이 `819687D7D1F114190ED2045F5CFD5A948E1690FD82265E7E41129212CD00FD22`로 일치한다. 내부·공개 HTTP 200과 필수 서비스 active를 확인했다.
- 운영 화면 검증: 로그인된 Chrome에서 기본 `opacity=0`·위쪽 off-screen, 상단 감지 띠 hover 후 `opacity=1`·정위치, 헤더 내부 이동 중 유지, 패널 바깥 이동 후 `opacity=0`, 설정 중 `pinned=true`, 설정 종료·포인터 이탈 후 `pinned=false`·`opacity=0`을 실제 좌표와 계산 style로 확인했다. 브라우저 console error는 0건이었다.
- 기록: `NAS_PROJECT_LOG.xlsx`의 Do_Not_Break, Feature_Index, Relation_Map, Code_Map, Patch_Log, Request_Archive, Generated_Check에 관련 행을 추가했고 재열기, 신규 문자열 깨짐, 수식 오류 0건, 변경 범위 렌더를 확인했다.
- 미완료: 없음. 터치 환경은 hover가 없으므로 기존 최상단 AI 버튼으로 패널 열기·닫기를 유지하고, 설정 접근은 키보드 focus-visible 경로를 보존한다.

### 2026-10-02 AI 휴지통 4개 선택 후 실제 복구 여부 진단

- 사용자 요청: AI가 `삭제된 항목 1번, 2번, 3번, 4번 모두 복구를 진행하겠습니다. 잠시만 기다려 주세요.`라고 답한 뒤 실제로 복구가 진행됐는지 확인한다. 이번 요청은 상태 확인만이며 복구 실행이나 코드 수정은 요청하지 않았다.
- 실제 대화·작업 원장: 해당 계정의 최신 대화에는 1~4번 선택 전송 직후 위 안내 문장이 저장되어 있다. 그러나 계정별 AI 작업 원장 `actions.json`은 존재하지 않아 복구 action의 생성·승인·실행·완료 기록이 전혀 없다.
- 파일 상태 교차검증: 원래 경로 `/cmoe work space`에는 `CMOE-Workspace-Setup-1.15.3/1.15.5/1.15.6/1.15.7-Windows.exe` 네 파일이 모두 없다. 반대로 계정별 `.nas_trash`에는 네 항목의 메타데이터와 실제 `content`가 모두 그대로 존재한다.
- 결론: 복구는 진행되지 않았다. AI가 미래 작업 안내 문장만 응답하고 `restore_trash_item` 실행 단계로 이어지지 않은 것이다. 휴지통 내용은 남아 있어 현재 복구 가능하지만, 사용자 명시 요청 없이 이번 진단에서는 복구하지 않았다.
- 후속 결함: 선택 프레임 전송 뒤 변경 문맥이 실제 도구 호출로 이어지지 않아도 `진행하겠습니다`, `잠시만 기다려 주세요` 같은 진행 예정 문구를 허용하는 공백이 남아 있다. 후속 수정 시 유효한 action 또는 같은 응답의 도구 호출이 없으면 이러한 진행 주장을 차단하고, 다중 선택을 최신 휴지통 ID에 재대조해 실제 복구 도구 호출로 이어지는 회귀 시험이 필요하다.

### 2026-10-02 AI 응답별 토큰 비용 표시

- 사용자 요청: AI 대화마다 현재 모델의 토큰 단가로 비용을 계산해 말풍선 맨 아래에 `1.32$`처럼 소수점 둘째 자리까지 작고 희미한 회색으로 표시한다.
- 구현: 서버가 OpenAI 응답별 input, cached input, output usage를 받아 비캐시 입력·캐시 입력·출력을 각각 계산하고, 그 시점의 모델·사용량·단가·확인일·공식 출처를 assistant 메시지의 `billing` 스냅샷으로 저장한다. 현재 운영 모델 `gpt-4.1-mini`와 날짜 고정 별칭만 공식 Standard 단가 입력 $0.40, cached input $0.10, output $1.60/100만 토큰으로 계산하며, 알 수 없는 모델은 잘못된 금액을 꾸며내지 않고 표시를 생략한다.
- UI: 새 assistant 메시지의 최하단 왼쪽에 `0.00$` 형식, `text.disabled`, 0.64rem, opacity 0.72로 표시한다. 마우스를 올리면 모델과 입력·캐시 입력·출력 토큰을 확인할 수 있다. 과거 메시지는 응답별 usage 원본이 없으므로 일일 누계로 역산하지 않고 표시하지 않는다.
- 현재 검증: 가격 계산 단위 시험 3/3, Windows backend 전체 168건 중 160 pass·8 환경 skip·0 fail, UI contract 121개 소스, production build 및 react-pdf 9.2.1/PDF.js API+Worker 4.8.69 gate, JavaScript 구문·diff 검사가 통과했다. `docs/NAS_PROJECT_LOG.xlsx`의 Do_Not_Break, Feature_Index, Relation_Map, Code_Map, Patch_Log, Request_Archive, Generated_Check에 구현·검증 내용을 추가하고 재열기·수식·신규 문자열·변경 범위 렌더를 확인했다. 운영 배포와 로그인된 실제 화면 검증 결과는 이어서 기록한다.
- 운영 배포: 기능·기록 commit `949fdf1`을 GitHub와 NAS 활성 브랜치에 fast-forward했다. NAS Linux 단가 시험 3/3과 변경 JavaScript 구문 검사가 통과했고 `msp-backend` restart/save 후 online이다. 로컬·staging·운영 `main.050cdd80.js` SHA-256은 `1602E83E387E4CB010AD0F3C372DEC52E561AD66626D23BA53112A5D7F07F723`으로 일치한다. `ssh`·`tailscaled`·`nginx`·`docker`·`pm2-root`·`cloudflared` active, 내부 AI status·공개 사이트·새 bundle HTTP 200을 확인했다.
- 운영 실화면: 로그인된 Chrome에서 최소 요청을 1회 실행했고 새 답변 `확인`의 최하단 왼쪽에 `0.00$`가 작고 희미한 회색으로 표시됐다. 실제 메타데이터는 `gpt-4.1-mini`, 입력 1,696·캐시 입력 0·출력 4토큰이며 계산액은 반올림 전 약 `$0.0006848`이다. 표시 computed style은 rgba(0,0,0,0.38), opacity 0.72, 8.64px였다. 새로고침 후에도 동일 billing 스냅샷과 tooltip이 유지됐고 브라우저 console error는 0건이었다. 기존 메시지는 의도대로 비용을 표시하지 않는다.
- 최종 기록: workbook의 관련 Feature_Index·Patch_Log·Generated_Check 상태를 `완료 · 운영 배포 · 실화면 검증`으로 갱신하고 artifact-tool export·재열기·수식 오류 0건·대상 행 검색·변경 범위 렌더를 다시 확인했다.

### 2026-10-02 AI 응답 비용 소수점 네 자리 표시

- 사용자 정정: AI 답변 하단의 USD 비용을 소수점 둘째 자리가 아니라 넷째 자리까지 표시한다.
- 수정: 비용 계산·저장·공식 단가 스냅샷은 그대로 유지하고 `AiAgentPanel.js`의 화면 문자열과 접근성 설명을 모두 `toFixed(4)`로 바꿨다. UI contract도 `0.0000$` 형식을 강제해 두 자리 표시로 되돌아가는 회귀를 막는다.
- 현재 검증: UI contract 121개 소스, production build `main.a90a9809.js`, react-pdf 9.2.1/PDF.js API+Worker 4.8.69 gate가 통과했다. workbook의 Do_Not_Break·Feature_Index·Relation_Map·Code_Map 기존 설명을 네 자리 기준으로 고치고 Request_Archive·Patch_Log·Generated_Check에 이번 정정을 추가했다. artifact-tool export·재열기·수식 오류 0건·신규 문자열 깨짐 검사·변경 범위 렌더를 확인했다. 운영 배포와 실화면 결과는 이어서 기록한다.
- 운영 배포: 코드·1차 기록 커밋 `9ac3e07`을 GitHub와 NAS 활성 브랜치에 fast-forward했다. 검증된 build를 static 먼저, index 마지막 순서로 배포했으며 로컬·staging·운영 `main.a90a9809.js` SHA-256은 `220FED43F8CEB82DE8FDE1F5D272D5032616D04648335A522CDA4AB942B1E88A`로 일치한다. `ssh`·`tailscaled`·`nginx`·`docker`·`pm2-root`·`cloudflared` active, 내부 AI status·공개 사이트·새 bundle HTTP 200과 NAS checkout clean을 확인했다.
- 운영 실화면: 새 유료 호출을 만들지 않고 이미 저장된 billing 스냅샷을 재사용해 새로고침 후 확인했다. 기존 gpt-4.1-mini 답변이 `0.0007$`, `0.0006$`, `0.0009$`처럼 네 자리로 표시됐고, 첫 답변의 접근성 설명은 `0.0007달러`, tooltip은 입력 1,696·캐시 입력 0·출력 4토큰을 유지했다. computed style은 rgba(0,0,0,0.38), opacity 0.72, 8.64px였고 브라우저 console error는 0건이었다.
- 최종 기록: workbook의 `PATCH-AI-CHAT-COST-4DP-2026-10-02`와 `2026-10-02 AI 비용 표시 소수점 네 자리` 상태를 `완료 · 운영 배포 · 실화면 검증`으로 갱신했다. artifact-tool export·재열기·수식 오류 0건과 변경 범위 렌더를 다시 확인했다.

### 2026-10-02 AI 선택 목록 휴지통 실제 복구 연결

- 사용자 요청: AI가 휴지통 1~4번을 복구하겠다고 답했지만 action도 실제 복구도 없었던 결함을 수정한다. 기존 네 파일은 이번 구현·자동 시험에서 건드리지 않는다.
- 확인된 원인: 선택 카드가 `1번 선택` 같은 일반 문장만 다시 보내고 서버에 저장된 선택 목록과 후속 요청을 결속하지 않았다. 따라서 모델이 복구 예정 문구를 만들 수는 있어도 최신 휴지통의 실제 `trashId`로 안전하게 변환하거나 action을 생성할 결정적 경로가 없었다.
- 구현 중 체크포인트: assistant 메시지에 서버 `messageId`와 허용된 `sourceTool`을 저장하고, 클라이언트는 원본 메시지 ID와 선택 번호만 전송한다. 서버는 저장된 프레임과 최신 휴지통을 재조회해 번호·이름·원래 경로·삭제 시각을 대조한 뒤에만 최대 50개를 하나의 `restore_trash_items` action으로 만든다. 승인 뒤에도 같은 항목을 다시 검증하고 각 복구의 성공·실패를 기록한다. stale·위조·순서 변경은 실제 복구 호출 전에 409로 차단한다.
- 사실성/비용: 실제 action·변경 이벤트가 없으면 `복구를 진행하겠습니다`, `잠시만 기다려 주세요` 같은 미래형 진행 주장도 서버가 차단한다. 휴지통 선택 후속은 모델을 다시 호출하지 않는 결정적 서버 경로라 추가 OpenAI 토큰을 소비하지 않는다. `ask_each`는 승인 카드까지, `auto_reversible`/`auto_all`은 계정 설정에 따라 즉시 실행하되 동일 idempotency key로 중복 복구를 막는다.
- 현재 검증: 신규 선택 결속·stale·위조·결과 문구 시험과 기존 AI runtime/response policy를 합쳐 29/29 통과했고, 승인 이후 목록이 바뀐 회귀는 실제 POST 0회임을 검증한다. UI contract 121개 소스와 diff check도 통과했다. 전체 회귀, 운영 배포, 격리된 실사용 파일의 화면 E2E는 아직 진행 중이므로 완료로 표시하지 않는다.
- 최종 자동 검증: Windows backend 전체 175건 중 167 pass·환경 의존 8 skip·0 fail, UI contract 121개 소스, production build와 react-pdf 9.2.1/PDF.js API·Worker 4.8.69 gate가 통과했다. 운영 NAS에서도 선택 복구 집중 시험 29/29와 verifier가 통과했다.
- 운영 배포: 기능 commit `c0c0431`을 GitHub와 NAS 활성 브랜치에 fast-forward하고 검증된 static을 파일 먼저, index 마지막 순서로 배포했다. 운영 번들 `main.225af495.js` SHA-256은 `43D106620BBFBA82A58144128987C1ACFA67B13E323D92F62F9DC634A7E92871`로 일치한다. `ssh`·`tailscaled`·`nginx`·`docker`·`pm2-root`·`cloudflared` active, `msp-backend` online, 내부 `127.0.0.1:3030`·공개 HTTPS·공개 번들 HTTP 200을 확인했다.
- 실제 계정 E2E: `cksdudproject` 루트에 검증용 `AI-복구-E2E-검증-20261002.txt` 한 개를 만들고 휴지통으로 이동했다. 첫 비관리자 시험 훅은 권한 오류로 상태 변경 없이 실패했으며 정확한 동일 대상에 `sudo`를 사용해 격리 시험을 이어갔다. 공개 Chrome에서 AI가 이 항목을 최신 목록 1번으로 표시했고 버튼은 새 계약인 `1개 복구 준비`로 바뀌었다. 선택 후 승인 카드의 `승인·실행`을 눌러 `선택한 1개 항목을 원래 위치로 실제 복구했습니다.`를 확인했다.
- 서버 교차검증: 원위치 파일 존재, 해당 휴지통 payload 제거, 계정별 `actions.json`의 `restore_trash_items` status `completed`, `restoredCount=1`, `failedCount=0`, 항목 결과 `success=true`를 직접 확인했다. 사용자의 기존 CMOE 설치 파일 네 개는 `.nas_trash`에 메타데이터와 내용이 그대로 남아 있으며 선택·복구하지 않았다. 검증용 파일만 성공 확인 뒤 원위치에서 제거했고 action 감사 기록은 보존했다.
- 기록/완료 경계: `NAS_PROJECT_LOG.xlsx`의 Do_Not_Break, Feature_Index, Relation_Map, Code_Map, Patch_Log, Request_Archive, Generated_Check에 구현·배포·실사용 검증을 추가하고 재열기·수식 오류 0건·신규 문자열·변경 범위 렌더를 확인했다. 이 결함은 실제 실행까지 완료됐으며, 기존 네 파일의 실제 복구는 사용자가 이번 요청에서 요구하지 않아 수행하지 않았다.

### 2026-10-02 AI 단순 목록 조회와 선택 UI 의도 분리

- 사용자 정정: `나 오늘 뭐 삭제했어?`처럼 삭제 내역만 묻는 조회 질문에는 복구 항목 선택 카드가 즉시 뜨면 안 된다. 실제 복구 요청 또는 선택 가능한 목록을 명시한 경우에만 선택 UI를 보여야 한다.
- 원인: `aiResponsePolicy`가 `list_trash`, `search_files` 등 목록 도구의 성공 결과가 있으면 현재 사용자 의도와 무관하게 `selectionFrame`을 항상 메시지에 저장했다. 과거 복구 요청이 collecting 상태일 때 `삭제했어?`, `복구됐어?` 같은 과거형 질문이 pending 변경 권한을 승계할 여지도 있었다.
- 수정: 선택 프레임은 현재 요청이 `선택 가능한 목록`, `번호로 보여줘` 등을 명시했거나 현재 요청에 승인된 변경 도구가 있을 때만 노출한다. 단순 목록 조회는 모델의 텍스트 결과만 유지한다. `했어/됐어/지워졌나요` 같은 과거형 질문은 이전 pending mutation을 승계하지 않도록 분류를 보강했다. 이 정책은 휴지통에만 하드코딩하지 않고 공통 목록 도구에 적용한다.
- 현재 검증: 집중 회귀 41/41, Windows backend 전체 180건 중 172 pass·환경 의존 8 skip·0 fail, `git diff --check` 통과. `나 오늘 뭐 삭제했어?`, `오늘 삭제한 파일 알려줘`, `휴지통 목록 보여줘`, `복구 가능한 파일이 뭐야?`는 `selectionFrame=null`이고, 명시적 선택 목록 요청과 실제 복원 요청은 기존 선택 프레임을 유지한다. 변경 권한이 있어도 모델이 선택을 요청하지 않은 무관한 목록에는 프레임을 붙이지 않는다. workbook 관련 7개 시트를 갱신하고 재열기·수식 오류 0건·문자·렌더를 확인했다.
- 배포·실화면 검증: 코드 commit `fb270d7`을 원격과 운영 NAS에 fast-forward하고 `msp-backend`를 재시작·저장했다. NAS 집중 회귀 41/41, ssh·tailscaled·nginx·docker·pm2-root·cloudflared active, PM2 `msp-backend` online, 내부 HTTP와 공개 HTTPS 모두 200을 확인했다. 로그인된 Chrome 공개 화면에서 정확히 `나 오늘 뭐 삭제했어?`를 보냈을 때 조회 답변과 비용 `0.0016 $`만 추가되고, 기존 `복구할 항목 선택` 제목 수는 5→5, `전부 복구 준비` 버튼 수는 2→2로 유지되어 새 선택 카드가 생성되지 않음을 화면으로 확인했다. 실제 파일 변경·복구는 실행하지 않았다.
- 완료 경계: 단순 목록 조회와 선택·변경 의도가 분리되었고 코드·자동 시험·운영 배포·실사용 UI까지 완료했다. `NAS_PROJECT_LOG.xlsx` 관련 7개 시트도 최종 배포 상태로 갱신하고 재열기·수식 오류 0건·렌더를 확인했다.

### 2026-10-02 AI 전 영역 조회·선택·실행 의도 공통화

- 사용자 정정: 삭제·복구뿐 아니라 파일, 사용자, 친구, 채팅, 알림, 노트, 연동 PC, 공유, 회의, 관리자 기능 등 모든 영역에서 조회 질문이 선택·변경 UI나 실행 권한으로 바뀌지 않아야 한다.
- 추가 발견: `알려줘`가 공통 실행 어미에 포함되어 `차단된 사용자 알려줘`, `읽음 처리된 알림 알려줘`, `연결 해제된 PC 알려줘`, `가입 승인된 계정 알려줘`, `삭제된 노트 알려줘` 같은 조회가 변경 권한을 얻을 수 있었다. 또한 휴지통 외 공통 선택 프레임도 클라이언트가 구조화된 `selection`으로 보내 서버의 휴지통 전용 실행 경로에 잘못 진입할 수 있었다.
- 수정 체크포인트: 일반 정보 요청과 실제 실행 명령을 분리하고, `누구에게 ... 알려줘/말해줘`만 명시적 채팅 전송으로 유지했다. 선택 프레임은 현재 승인된 변경 도구와 호환되는 조회 도구 결과에만 결속한다. 휴지통 선택만 저장된 메시지와 최신 휴지통을 서버에서 결정적으로 재대조하며, 그 밖의 선택은 안전한 표시 문자열로 다시 대화에 보내 모델이 최신 조회 도구로 재검증하게 했다.
- 최종 검증: 집중 정책·선택 회귀 34/34, UI contract 121개 소스, Windows backend 전체 185건 중 177 pass·환경 의존 8 skip·0 fail, NAS backend 전체 185건 중 179 pass·런타임 의존 6 skip·0 fail, `git diff --check` 통과. 운영 NAS에서 `CI=false DISABLE_ESLINT_PLUGIN=true npm run build`가 성공했고 PDF.js API/Worker 4.8.69 일치를 확인했다. `ssh`, `tailscaled`, `nginx`, `docker`, `pm2-root`, `cloudflared`는 active, `msp-backend`는 online, 내부와 공개 HTTP는 모두 200이다.
- 운영 배포: commit `a39c93e`을 NAS에 fast-forward하고 정적 파일을 index 마지막 순서로 배포했다. build·`/var/www/html`·public의 `main.2ce32f2a.js` SHA-256은 모두 `c27ae3e26a23085d016b18f2b9a87c694e7f3140ca95d79f11e1a6bd45c7217b`로 일치한다.
- 공개 실화면: Chrome의 기존 로그인 세션에서 `차단된 사용자 알려줘`, `연결 해제된 PC 알려줘`, `노트 목록 알려줘`를 연속 실행했다. 각각 정보 답변만 반환했으며 기존 복구 선택 카드 5개와 기존 승인 안내 2개가 세 요청 후에도 5개·2개로 유지되어 새 선택 UI나 변경 승인이 만들어지지 않았다. 실제 파일·계정 상태를 변경하는 작업은 실행하지 않았고 AI 조회 메시지 세 건만 추가했다.

### 2026-10-02 Excel 중복 제거 결과 흰 화면 진단

- 사용자 요청: NAS에서 `Excel_6개_전체시트_중복제거.xlsx`를 열었을 때 내용이 안 보이고 하얀 화면만 나오는 원인을 확인한다. 이번 요청은 진단 범위이며 파일 내용이나 운영 설정은 변경하지 않는다.
- 실제 화면 재현: 공개 NAS의 로그인된 Chrome에서 해당 파일 창을 열었다. 파일명·저장·인쇄·창 제어가 있는 FileViewer 껍데기는 열렸지만 문서 내용과 OnlyOffice 편집기 UI는 전혀 생성되지 않았다. DOM에도 실제 문서 편집기 iframe이 없어서 파일이 단순히 빈 시트로 표시된 경우와 구분된다.
- HTTP 교차검증: 공개 `/onlyoffice/web-apps/apps/api/documents/api.js`, `/onlyoffice/healthcheck`, 스프레드시트 편집기 리소스가 모두 HTTP 502였다. NAS backend의 `127.0.0.1:3030/onlyoffice/...` 프록시도 `OnlyOffice proxy failed` 502였고, 컨테이너 포트 `127.0.0.1:8080` 직접 요청은 연결이 리셋됐다.
- 확정 원인: Docker의 `onlyoffice/documentserver` 컨테이너는 상태만 `running`이지만 실제로는 `/app/ds/run-document-server.sh`와 `sleep 1`만 남아 있고 nginx·supervisor·문서 서버 포트가 시작되지 않았다. 로그는 빈 호스트·포트에 대해 `nc: port number invalid`와 `Waiting for connection to the  host on port `를 반복한다. 컨테이너 내부 `/etc/onlyoffice/documentserver/local.json`이 2026-09-14 시각의 0바이트 파일이며 별도 영구 마운트도 아니다. 시작 스크립트가 여기서 DB·RabbitMQ 주소를 읽지 못해 빈 연결 정보를 기다리는 단계에서 멈춘 것이 흰 화면의 직접 원인이다.
- 결론/안전 경계: 현재 증상은 중복 제거 결과 파일의 내용이나 확장자 때문에 발생한 것으로 볼 근거가 없고, 파일을 가져오기 전 문서 뷰어 SDK 자체가 죽어 발생한다. 이번 진단에서는 사용자 파일, OnlyOffice 컨테이너, DB, nginx를 수정하거나 재시작하지 않았다. 후속 복구에서는 기존 데이터 볼륨을 보존한 채 `local.json`의 정상 설정을 복구하고, OnlyOffice healthcheck·SDK 200·해당 XLSX 실화면 렌더링까지 순서대로 검증해야 한다.

### 2026-10-02 OnlyOffice 복구 시도 중 NAS 오프라인 전환

- 사용자 요청: 손상된 OnlyOffice 설정을 복구하고 실제 문서 화면까지 확인한다.
- 진행: 기존 OnlyOffice 데이터 볼륨을 보존하고 0바이트 `local.json`을 백업한 뒤 동일 이미지의 정상 기본 설정과 현재 컨테이너 환경을 대조하는 최소 복구 절차를 시작했다. 첫 읽기 직전에 NAS 접속이 끊겨 운영 파일·컨테이너에는 아직 어떤 변경도 하지 않았다.
- 현재 장애 근거: Windows Tailscale 상태는 NAS `100.80.39.112`를 `offline, last seen 21d ago` 및 `peer's node key has expired`로 표시한다. LAN `192.168.45.30`과 Tailscale 주소의 22·80·3030·8080 TCP가 모두 닫혀 있고 공개 `https://filemanager-nas.com`은 Cloudflare 530이다. 따라서 SSH·웹·backend·OnlyOffice 모두 현재 접근 불가다.
- 미완료/다음 행동: NAS 본체와 네트워크가 다시 온라인이 되어 SSH가 복구되어야 작업을 계속할 수 있다. 복구 후에는 컨테이너 inspect 백업, 정상 이미지의 `local.json` 추출·비밀값 비노출 대조, 손상 파일 백업, 최소 교체, 컨테이너 재시작, healthcheck와 SDK HTTP 200, 대상 XLSX 실화면 렌더링을 순서대로 검증한다. 서버 checkout 동기화도 접속 복구 뒤 수행해야 한다.

### 2026-10-08 OnlyOffice 설정 복구 및 대상 XLSX 렌더링 검증

- 사용자 요청: NAS가 다시 켜진 상태에서 0바이트 OnlyOffice 설정을 복구하고 문서가 실제로 처리되는지 확인한다.
- 복구: LAN SSH `192.168.45.30` 연결을 확인한 뒤 `/home/limchanyoung/onlyoffice-recovery-20261008`에 기존 0바이트 `local.json`과 사설망 허용 전 설정을 각각 백업했다. 현재 컨테이너와 동일한 `onlyoffice/documentserver` 이미지에서 유효한 993바이트 기본 `local.json`을 별도 임시 컨테이너로 추출해 JSON 유효성 및 내부 PostgreSQL·RabbitMQ localhost 구성을 확인하고, 사용자 데이터 볼륨을 유지한 채 손상 파일만 교체했다.
- 내부 통신 정책: 기본 설정 복구 후 DocumentServer가 NAS backend 주소 `172.17.0.1:3030`을 사설 IP라는 이유로 차단하는 것을 실제 변환 오류로 확인했다. 기존 FileViewer 설계가 이 Docker bridge 주소를 사용하므로 `services.CoAuthoring.request-filtering-agent.allowPrivateIPAddress=true`만 적용했다. 메타데이터 IP 허용은 켜지 않았고 JWT 설정·사용자 파일·DB 데이터는 변경하지 않았다.
- 서비스 검증: PostgreSQL, RabbitMQ, supervisor, nginx, `ds:docservice`, `ds:converter`가 정상 시작됐다. 컨테이너 재시작 시험 뒤 4번째 5초 주기 안에 healthcheck가 HTTP 200으로 복구됐고, `ds:docservice`와 `ds:converter`는 RUNNING이었다. 직접 `127.0.0.1:8080/healthcheck`, backend `/onlyoffice` SDK 프록시, 공개 `/onlyoffice/healthcheck`, 공개 SDK가 모두 HTTP 200이며 SDK 크기는 64,320바이트다.
- 대상 파일 검증: `/mnt/nas/users/cksdudproject/Excel_6개_전체시트_중복제거.xlsx`는 207,022바이트이고 ZIP 무결성 검사에 통과했으며 worksheet XML 3개가 있다. 계정·경로 검증이 포함된 기존 내부 파일 endpoint로 OnlyOffice가 이 파일을 직접 읽어 PDF로 변환했고, 결과는 HTTP 200, 377,048바이트, `%PDF-` 시그니처와 SHA-256 `c9fabe3d1e71d001acc314f6f7e1a099951bd1c64a15d568684d5c2fe9b200d0`으로 확인됐다. 원본 XLSX는 수정하지 않았다.
- 화면 검증 경계: 공개 Chrome 로그인과 NAS 파일 관리자는 정상 열렸지만 저장된 브라우저 세션은 대상 파일 소유 계정과 달라 해당 XLSX가 목록에 없었다. 계정 세션을 강제로 종료·전환하지 않았으며, 이번 복구는 서비스·공개 리소스·재시작·실제 대상 파일 렌더링까지 검증됐다. 소유 계정에서 파일을 다시 여는 최종 육안 확인만 사용자 세션에서 가능하다.
- 기록 범위: 운영 설정 복구이며 추적 코드나 제품 기능 변경은 없어 `NAS_PROJECT_LOG.xlsx`는 수정하지 않고 이 릴레이에만 복구·검증·롤백 위치를 기록한다.

### 2026-10-15 NAS 전용 메일 도메인 도입 가능성 검토

- 사용자 질문: NAS 플랫폼 전용 메일 도메인과 사용자별 메일 주소를 만들 수 있는지 확인한다. 이번 요청은 가능성 검토이며 DNS·메일 계정·NAS 서비스는 변경하지 않는다.
- 현재 DNS 확인: `filemanager-nas.com`의 권한 DNS는 Cloudflare(`emerson.ns.cloudflare.com`, `serenity.ns.cloudflare.com`)이며, 조회 시점에 apex MX와 `_dmarc` TXT 레코드는 없다. 따라서 기존 메일 이전 충돌 없이 새 메일 구성을 설계할 수 있고, MX/TXT 추가는 현재 웹 A/CNAME과 별개라 웹사이트 주소를 바꿀 필요가 없다.
- 권장 구조: 소수 사용자 운영에서는 `사용자@filemanager-nas.com` 주소와 실제 송수신·스팸 차단·평판 관리를 전문 메일 제공자에 맡기고, NAS는 계정 연결 UI, 알림, 선택적 보관·검색만 담당하는 하이브리드 구성이 가장 안전하다. 수신 전달만 필요하면 Cloudflare Email Routing으로 기존 받은편지함에 전달할 수 있으나, 동일 도메인 주소로 정상 회신·발송하려면 별도 SMTP/메일 제공자와 SPF·DKIM·DMARC가 필요하다.
- 완전 자체 호스팅 경계: NAS에 Stalwart/Mailcow류를 설치하는 것은 가능하지만 외부 SMTP 25번 포트, 고정 공인 IP, 해당 IP의 PTR/rDNS, TLS, MX·SPF·DKIM·DMARC, IP 평판·스팸·백업·24시간 장애 대응이 필요하다. 현재 Cloudflare 웹 터널만으로는 일반 인터넷 메일 서버의 직접 SMTP 수신 조건을 대신할 수 없으므로, 회선과 공인 IP 조건을 확인하기 전에는 NAS 자체 메일 서버를 운영안으로 확정하지 않는다.
- 후속 결정 항목: (1) 주소만 필요해 기존 Gmail 등으로 전달, (2) 독립 받은편지함과 송수신, (3) NAS 플랫폼 안에 웹메일까지 통합 중 어느 범위를 원하는지 사용자 선택 후 제공자·비용·DNS·보관 정책을 확정한다.

### 2026-10-15 `cresero.com` 메일 도메인 후보 점검

- 사용자 보고: 사용자가 별도로 보유한 `cresero.com`을 NAS 관련 메일 도메인 후보로 검토한다. 소유권은 사용자 보고이며 이번 요청에서는 DNS·계정·웹서비스를 변경하지 않는다.
- 실시간 확인: `https://cresero.com/`과 `https://www.cresero.com/`은 HTTP 200이며 제목은 `Cresero · 가능성을 심고, 가치를 키웁니다`로 기존 웹사이트가 운영 중이다. 권한 DNS는 `filemanager-nas.com`과 같은 Cloudflare nameserver 두 개를 사용한다.
- 메일 충돌 여부: apex MX·TXT와 `_dmarc` TXT, `mail` A, `autodiscover` CNAME은 조회되지 않았다. 현재 DNS 기준으로 기존 메일 서비스가 연결된 흔적이 없어 새 MX·SPF·DKIM·DMARC를 추가하기 좋은 상태이며, 웹 A/AAAA 레코드는 그대로 두면 사이트 운영과 메일을 함께 유지할 수 있다.
- 권장 주소/구조: 브랜드 대표 주소는 `admin@cresero.com`, `contact@cresero.com`, `support@cresero.com`처럼 apex 도메인을 사용한다. `mail.cresero.com`은 필요할 경우 메일 서버·웹메일 호스트 이름으로 예약하고, 실제 사용자 주소를 불필요하게 `사용자@mail.cresero.com`으로 길게 만들지 않는다. 송수신은 전문 제공자, NAS는 계정 연동·알림·선택적 보관을 담당하는 하이브리드 권장을 유지한다.
- 다음 단계: 실제 변경 전에 원하는 계정 수, 기존 Gmail 전달만 필요한지 독립 받은편지함이 필요한지, NAS 플랫폼 웹메일 통합 범위를 확정하고 제공자별 비용·보관·API/IMAP·SMTP 조건을 비교한다.

### 2026-10-15 `사용자ID@cresero.com` 독립 메일 서비스 요구 확정

- 사용자 요구: NAS 사용자마다 `사용자ID@cresero.com` 주소를 만들고 Gmail처럼 독립 받은편지함과 송수신이 가능한 메일 서비스로 제공한다. 기존 Gmail 등에 전달만 하는 별칭 구조로 축소하지 않는다.
- 현재 설계 판단: `cresero.com`은 앞선 실시간 점검에서 웹사이트는 정상 운영 중이고 메일 MX가 비어 있었다. 웹 A/AAAA는 유지한 채 MX·SPF·DKIM·DMARC를 별도로 구성할 수 있다. 실제 DNS 변경이나 메일 계정 생성은 이번 요청에서 수행하지 않았다.
- 권장 1차 구조: 송수신·스팸 필터·IP 평판은 전문 메일 백엔드가 담당하고, NAS는 사용자 UID와 메일 계정 연결, 관리자 생성·정지·복구, NAS 플랫폼 메일 UI, 첨부파일의 NAS 저장 연동을 담당한다. Zoho Mail은 공식 사용자 생성·정지 API와 사용자별 사서함을 제공하므로 초기 연동 후보이며, 자가 호스팅이 필요해질 경우 JMAP·IMAP·SMTP를 지원하는 Stalwart를 이전 후보로 둔다.
- 필수 계정 규칙: 화면 이름이 아니라 변경되지 않는 NAS UID에 메일 계정을 결속한다. 로컬 파트는 소문자 영문·숫자·점으로 제한하고 예약어·중복·유사문자 충돌을 막는다. NAS 사용자 이름 변경은 기존 주소 삭제가 아니라 새 주소 또는 별칭 추가로 처리한다. NAS 계정 삭제 시 사서함을 즉시 지우지 않고 정지·보존 기간·관리자 복구 단계를 둔다.
- Gmail형 최소 범위: 받은편지함, 보낸편지함, 임시보관함, 휴지통, 읽음/별표, 검색, 대화 묶음, 첨부 업로드·다운로드, 스팸 신고, 모바일 대응을 포함한다. 대표 주소 `admin`, `contact`, `support`와 SMTP 필수 주소 `postmaster`, `abuse`는 일반 사용자 이름으로 선점하지 않는다.
- 보안·운영 경계: NAS 로그인 비밀번호를 외부 메일 제공자에 그대로 복제하지 않는다. API/OAuth 자격정보는 서버 비밀 저장소에만 보관하고 Git·릴레이·브라우저에 노출하지 않는다. 관리자 권한과 메일 관리자 권한을 분리하고 계정 생성·정지·별칭 변경을 감사 로그에 남긴다.
- 다음 안전 작업: 예상 사용자 수와 메일 UI 범위를 기준으로 전문 백엔드 후보의 현재 요금·API·보관 한도를 비교한 뒤, 테스트 주소 1개로 도메인 검증→MX/SPF/DKIM/DMARC→외부 송수신·스팸·회신 검증을 끝내고 NAS 계정 자동 프로비저닝을 연결한다.

### 2026-10-15 Cresero 개인·직책·부서 메일 주소 정책 초안

- 사용자 질문: 최고 운영자와 직급별 사용자가 일반적으로 어떤 형태의 회사 메일 주소를 사용하는지 확인하고 `cresero.com` 주소 정책에 반영한다.
- 권장 원칙: 직급을 개인의 기본 주소에 넣지 않는다. 개인 사서함은 `이름@cresero.com` 또는 충돌 시 `이름.성@cresero.com`처럼 재직자가 바뀌어도 개인을 식별하는 주소를 사용한다. 직책·부서 주소는 별칭 또는 공유 사서함으로 분리한다.
- 경영진 예시: 대표이사 `ceo@cresero.com`, 최고운영책임자 `coo@cresero.com`, 기술책임자 `cto@cresero.com`, 재무책임자 `cfo@cresero.com`, 창업자 `founder@cresero.com`. 각 직책 주소는 해당 재직자의 개인 사서함이나 승인된 공유 사서함에 연결하며 인사 변경 때 연결 대상만 교체한다.
- 조직 주소 예시: `management`, `hr`, `finance`, `sales`, `marketing`, `support`, `security`, `legal`, `press`, `partners`를 부서·업무용 공유 주소로 사용한다. `manager`, `staff`, `employee1`처럼 직급만 나타내는 모호한 개인 주소는 피한다.
- 소규모 Cresero 권장 시작안: 실제 로그인 사서함은 개인 주소 하나만 만들고, `ceo`, `coo`, `contact`, `support` 등은 별칭 또는 공유 사서함으로 연결한다. 메일 서명에서 이름·직책·부서를 표시하며 주소만으로 직급을 강제하지 않는다.
- 예약 주소: `postmaster`와 `abuse`는 외부 SMTP 운영 필수 연락 주소로 보호하고, `admin`, `security`, `billing`, `noreply`도 일반 사용자가 선점하지 못하게 한다. `noreply`는 정말 회신을 받지 않는 자동 알림에만 사용한다.
- 다음 결정: 개인 주소 형식을 한글 이름 로마자 표기 기반으로 할지 NAS 로그인 ID와 동일하게 할지 확정하고, 중복 이름·퇴사·직책 변경·별칭 인계 규칙을 계정 프로비저닝 정책에 연결한다.

### 2026-10-15 회사 메일 주소 관행 설명 교정

- 사용자 확인: 앞서 제시한 `ceo`, `coo`, `cto`, `managers` 등의 주소가 실제 회사에서 일반적으로 모두 사용되는지 재확인했다.
- 교정: 앞 목록은 사용 가능한 주소 체계 예시이지 모든 회사가 각각을 실제 독립 사서함으로 만드는 표준이 아니다. 일반적인 개인 기본 주소는 `이름@도메인` 또는 `이름.성@도메인`이고, `support`, `sales`, `hr`, `finance`, `contact` 같은 기능 주소가 실제 공용 사서함·그룹으로 널리 쓰인다.
- 직책 주소 경계: `ceo`, `coo`, `cto`, `founder`는 회사 필요에 따라 별칭·전달 주소로 둘 수 있지만, 임원도 보통 개인 주소를 기본으로 사용한다. `executives`, `managers`, `all`은 외부 공개 사서함보다 내부 배포 그룹으로 쓰는 편이 자연스럽다.
- Cresero 권장안: 개인별 실제 사서함을 기본으로 만들고 `contact`, `support`, `admin` 같은 필요한 기능 주소만 우선 추가한다. `ceo` 또는 `coo`는 실제 운영 필요가 확인될 때 개인 사서함에 연결되는 별칭으로 추가하며 불필요한 직책 사서함을 대량 생성하지 않는다.

### 2026-10-15 Cresero 조직 명단·메일·내외부 가입 정책 설계

- 사용자 요구: NAS 서버 안에서 메일과 조직 명단의 보안을 설정하고 직책별 주소를 준비한다. 회사 내부 계정과 회사 외부 계정을 구분하며, 가입 가능한 메일 주소·도메인 정책과 가입 후 사용자 수정 범위도 관리한다.
- 구조 교정: 모든 직책을 빈 실제 사서함으로 미리 만들지 않는다. 직책·부서·권한은 조직도 템플릿으로 등록하고, 재직자에게 개인 사서함을 만든 뒤 `ceo`, `coo`, `support` 같은 주소를 별칭·공유 사서함·배포 그룹 중 용도에 맞게 연결한다. 직책이 공석이면 연결을 중지하거나 지정 관리자에게 인계하며 고아 사서함을 만들지 않는다.
- 계정 유형: `internal`은 임직원 개인 계정과 Cresero 사서함, `external`은 고객·협력자·초대 손님의 외부 검증 주소, `service`는 자동화·봇, `shared`는 부서 공동 사서함, `group`은 수신자를 묶는 배포 그룹으로 분리한다. NAS의 master/admin 권한과 회사 직급은 별도 축으로 유지한다.
- 가입 정책: 내부 계정은 공개 회원가입으로 만들지 않고 관리자 사전 생성 또는 일회성 초대와 신원 확인 뒤 `@cresero.com` 주소를 발급한다. 외부 계정은 본인 이메일 인증을 거치며 기본적으로 Cresero 사서함을 받지 않는다. 협력사 도메인 allowlist, 개별 초대, 공개 가입 허용 여부를 서비스별로 설정하고 일회용·차단 도메인, 가입 속도 제한, 중복·유사 주소를 검사한다.
- 사용자 수정 범위: 사용자는 표시 이름, 프로필, 서명, 언어, 알림, 복구 수단을 변경할 수 있다. 기본 메일 주소, 내부/외부 유형, 고용 상태, 직책, 부서, 역할·권한, 공유 사서함 소유권, 외부 자동 전달은 관리자 또는 승인 절차로만 변경한다. 선호 별칭은 사용자가 요청하고 관리자가 승인할 수 있다.
- 보안 기본값: MFA와 가능하면 패스키를 지원하고 관리자·메일 관리자 계정에는 강제한다. 세션은 기기별 조회·원격 해제, 유휴·전체 만료, 중요 변경 재인증을 적용한다. 비밀번호나 메일 제공자 자격정보를 복제·평문 저장하지 않고 서버 비밀 저장소에 둔다. 가입·직책·별칭·전달·공유·관리자 작업을 감사 로그에 남기고 첨부 악성코드 검사, 발송 속도 제한, 스팸·피싱 신고, 백업·보존·퇴사자 정지 및 복구 절차를 둔다.
- 조직 명단 공개 범위: 내부 사용자는 필요한 조직·연락처를 보되 외부 사용자는 초대 관계와 공유된 최소 프로필만 본다. 전화번호·복구 주소·개인 식별정보는 명단 검색 결과에 기본 노출하지 않는다.
- 구현 순서: 조직·계정 유형과 가입 정책 데이터 모델→내부 관리자 초대와 외부 이메일 인증→개인 사서함·별칭·공유 사서함 프로비저닝→조직 명단·검색 범위→MFA·세션·감사·퇴사/인계→테스트 도메인 송수신 순서로 진행한다. 실제 DNS와 운영 메일 계정은 각 단계의 회귀·복구 시험 전에는 변경하지 않는다.

### 2026-10-15 Cresero 조직·메일 제어면 1차 구현

- 사용자 요청: `cresero.com` 조직 명부, 직책·부서, 내부/외부 회원가입, 계정별 메일 주소와 보안 정책을 NAS 플랫폼에 안전하게 구성한다.
- 구현: `backend/organizationDirectory.js`의 Git 제외 JSON 원장에 INTERNAL/EXTERNAL/SERVICE/UNCLASSIFIED, 부서·직책, 기본 `contact/support/admin/security/postmaster/abuse@cresero.com` 주소, 제공자 상태, 가입 정책, 명부, 감사 이력을 원자적으로 저장한다.
- 보안·권한: 내부 계정은 MASTER 일회용 초대만 허용하고 외부도 기본 초대제다. 32-byte token의 SHA-256 해시만 저장하고 이메일 일치·만료·일회용·취소를 검증한다. NAS 역할과 회사 직책을 분리했고, 사용 중인 부서·직책 ID 삭제는 거부한다.
- 기존 계정: 임직원으로 자동 승격하지 않고 `UNCLASSIFIED` + `REVIEW_REQUIRED`로 등록한다. MASTER 분류 후에만 예정 개인 주소를 만들며 외부 계정에는 기본 Cresero 사서함을 발급하지 않는다.
- API/UI: 가입 정책·관리 상태·정책·구조·초대·취소·계정 수정 API와 설정의 `조직·메일` 화면을 추가했다. `organizationChanged` socket으로 다른 관리 화면도 즉시 갱신한다.
- fail-closed: 제공자는 `UNCONFIGURED`, 주소는 `PLANNED`로 표시한다. 제공자 ACTIVE 전에는 외부 이메일 본인 확인을 전제로 한 `ADMIN_APPROVAL`을 켤 수 없으며 실제 송수신 완료로 표시하지 않는다.
- 현장 근거: NAS 8 CPU, 약 21GiB RAM, 시스템 디스크 약 1.6TiB 여유, NAS 디스크 약 1.7TiB 여유다. outbound TCP 25는 열려 있지만 공인 IP `1.234.92.152`의 PTR이 없고 메일 포트는 미구성이라 직접 SMTP보다 전문 제공자/relay가 안전하다.
- 검증: Windows backend `*.test.js` 51개 파일 전체 0 fail, UI contract 122개 소스, React production bundle, react-pdf 9.2.1/PDF.js API+Worker 4.8.69, JavaScript 구문·diff 검사가 통과했다. Windows 일반 build는 기존 npm/pnpm ESLint plugin 경로 중복으로 실패해 `DISABLE_ESLINT_PLUGIN=true`로 코드 컴파일을 따로 성공시켰다. NAS Linux에서는 표준 build를 다시 검증해야 한다.
- 문서: `docs/NAS_PROJECT_LOG.xlsx`의 10개 관련 시트와 전용 `docs/programs/NAS_MAIL_SPEC.xlsx`를 artifact-tool로 갱신·생성했고, 재열기·수식 오류 0·신규 문자 깨짐 없음·주요 시트 렌더를 확인했다.
- 보류: 실제 `@cresero.com` 송수신, 제공자 프로비저닝, SPF/DKIM/DMARC, NAS 웹메일, 특권 계정 WebAuthn/TOTP는 아직 미구현이다. 사용자가 메일 제공자 가입·요금제를 선택하고 Cloudflare OAuth에 DNS Edit 범위를 승인한 뒤 샌드박스 사서함 1개로 프로비저닝·정지·복구·외부 송수신을 검증해야 한다.
- 운영 배포: 사전 데이터를 `/home/limchanyoung/msp-backups/org-mail-20261015-predeploy`에 보존하고 commit `826c502`를 NAS에 fast-forward했다. Linux backend 51개 test files·UI contract 122 source·production/PDF.js build가 통과했고 PM2와 6개 필수 서비스가 active다. 공개 policy·site·`main.4f405bb2.js`는 HTTP 200, 비인증 admin API는 403이며 25개 members와 25개 identities가 일치한다. build/staging/운영 bundle SHA-256은 `a2518f7c8d161587ec3260bba0ecc084eaa4493ac0d47b3093fc4f590667f8c5`로 일치한다. 브라우저에서 외부·내부 가입 분기와 `@cresero.com` 안내를 실제 확인했고 console error는 0건이다. 표준 Linux build의 유일한 실패는 기존 `copyTextToClipboard.js` ESLint의 `globalThis` 환경 설정 문제였으며 ESLint webpack plugin만 분리한 동일 production compile은 성공했다.

### 2026-10-16 Cresero 메일과 기존 메시지 통합 구조 검토

- 사용자 요청: 실제 `@cresero.com` 메일 연동을 구현하기 전에 기존 NAS 메시지와 완전히 합칠지, 별도 프로그램으로 둘지, 두 방식을 함께 지원할지 결정한다. 이번 단계는 설계 검토이며 실제 제공자 가입·DNS·사서함·송수신 상태는 변경하지 않는다.
- 현재 코드 근거: 기존 채팅은 NAS 사용자 UID, 친구·그룹 대화, Socket.IO 실시간 이벤트, 읽음 상태, 첨부 번들, NAS 수신 파일 저장과 계정별 알림을 중심으로 동작한다. 조직·메일 제어면은 사용자 UID와 예정 메일 주소·직책·가입 정책을 연결하지만 제공자 상태는 계속 `UNCONFIGURED`, 사서함 상태는 `PLANNED`이고 실제 메일 원문·스레드·발송 원장은 없다.
- 권장 결정안: 사용자 화면은 하나의 `커뮤니케이션` 허브로 통합하고 왼쪽 또는 상단에서 `메시지`, `메일`, `알림`을 명확히 전환한다. 기존 메시지 창을 없애지 않고 기존 진입 버튼은 이 허브의 메시지 탭으로 연결하며, 메일은 같은 앱의 별도 탭·별도 창으로도 열 수 있게 한다.
- 분리해야 할 엔진: 내부 메시지 원장과 외부 메일 원장을 하나의 conversations/messages 구조로 합치지 않는다. 메일은 외부 수신자, MIME, Message-ID/References, 스팸·반송·DKIM·전달 상태와 제공자 장애를 다뤄야 하므로 제공자 API의 사서함을 원본으로 삼고 NAS에는 UID 매핑, 최소 색인·캐시, 사용자 설정, 감사 상태만 저장한다. 채팅 장애와 메일 장애가 서로 전파되지 않게 별도 adapter·queue·retry·health 상태를 둔다.
- 공유 통합 지점: 조직 명부의 NAS UID와 검증된 Cresero 주소를 하나의 연락처 카드에서 보여주고, 전체 안 읽음 수와 운영 알림은 공통 알림 계층에서 집계한다. NAS 파일 선택기, 사용자 검색, 접근 권한 검사는 공유하되 `메일 첨부`, `만료 공유 링크`, `NAS 메시지 첨부`의 의미와 제한을 화면에서 구분한다.
- 교차 동작: 메시지 내용을 메일로 보내기와 메일을 NAS 메시지로 공유하기는 자동 변환이 아니라 명시적 사용자 동작으로 제공한다. 외부 발송 전에는 받는 사람·제목·첨부/공유 링크·외부 공개 범위를 최종 확인하고, 메일 첨부를 NAS에 저장할 때는 계정 루트 경계·할당량·악성 파일 검사를 거친다. AI도 내부 메시지 전송과 외부 메일 발송을 서로 다른 도구·승인 범위로 취급한다.
- 제공자 검토: Zoho Mail 공식 API는 조직 사용자 생성·조회·정지, TFA/수신/발신 상태, 별칭, 폴더·메시지·스레드·첨부를 지원하므로 현재 NAS 제어면과 연결하기 쉬운 1차 후보다. Stalwart는 JMAP·IMAP·SMTP를 제공하지만 인터넷 공개 SMTP와 지속 보안 운영 부담이 커 향후 자체 호스팅 이전 후보로 유지한다. Cloudflare Email Routing/Email Service는 라우팅·발송 구성 요소로는 쓸 수 있어도 현재 요구하는 사용자별 Gmail형 사서함의 단독 원본으로 확정하지 않는다.
- 확정이 필요한 경계: 권장 UI·엔진 구조는 위 혼합형으로 제안한다. 실제 구현 전에는 메일 제공자와 요금제, 관리자 OAuth 연결, Cloudflare DNS 변경 승인, 테스트 사서함 1개를 확정해야 한다. 이 외부 선택 전에는 `providerReady`를 거짓으로 바꾸거나 사용자 주소를 ACTIVE로 표시하지 않는다.

### 2026-10-16 가입 ID 기반 Cresero 주소 예약 및 기존 NAS 계정 연결

- 사용자 요구: 앞으로 NAS 회원가입 때 입력한 ID와 같은 `ID@cresero.com` 주소를 자동 준비하고, 기존 Cresero 주소와 중복·혼동되지 않게 하며, 이미 준비한 사람 계정도 NAS 계정과 연결한다.
- 구현: 신규 가입 ID를 소문자 영문·숫자·점으로 제한하고 NAS 사용자, 승인 대기 사용자, 조직 identity, 공용·시스템 주소, 가입 예약을 하나의 이름공간으로 검사한다. 가입 요청 시 주소를 `userUid`에 예약하고 승인 시 identity로 승격하며 거절 시 예약을 해제한다. ID 중복 확인 화면에는 실제 예약될 주소와 충돌 원인을 표시한다. 내부·외부 구분과 무관하게 승인된 사용자에게 정책이 켜진 경우 주소를 준비한다.
- 기존 NAS 계정: 서버 시작 시 기존 승인 계정을 조직 identity와 대조하여 충돌 없는 이메일형 로그인 ID에는 같은 `@cresero.com` 주소를 `PLANNED`로 연결한다. 예약어, 한글, 형식 불일치, 충돌은 임의 이름을 만들거나 계정을 합치지 않고 `REVIEW_REQUIRED`로 남긴다. 점이 포함된 ID도 개인 저장공간 `users/<id>`에서 안전하게 동작하도록 경로 검증을 보완하고 선행·후행 점, 연속 점, 경로 탈출은 차단한다.
- 계정 경계: `contact`, `support`, `admin`, `security`, `postmaster`, `abuse`는 공유·시스템 주소이며 사람용 NAS 로그인 계정으로 만들지 않는다. 실제 메일 제공자는 여전히 `UNCONFIGURED`이므로 현재 단계는 주소 예약·NAS identity 연결이지 실제 송수신 사서함 생성이 아니다. Cresero Event Studio는 별도 인증·세션 체계라 비밀번호 해시를 복사하거나 같은 문자열만으로 자동 병합하지 않으며, 검증된 SSO 또는 일회성 활성화 연결 전에는 계정 이관 완료로 표시하지 않는다.
- 로컬 검증: backend 51개 test files 전체 0 fail(환경 의존 skip 유지), UI contract 122 source, production build `main.8c853416.js`, react-pdf 9.2.1/PDF.js API+Worker 4.8.69, JavaScript 구문·diff 검사를 통과했다. 운영 배포, 기존 계정 백필 수량, 실제 가입 화면 E2E와 외부 메일 제공자 동기화는 이어서 검증한다.
- 운영 배포·검증: 커밋 `f53a05d`를 GitHub와 NAS 활성 브랜치에 fast-forward하기 전 `members.json`, `organization_directory.json`, 기존 index를 `/home/limchanyoung/msp-backups/org-mail-id-20261016-predeploy-f53a05d`에 제한 백업했다. NAS Linux backend 51개 test files, UI contract 122 source, production/PDF.js build가 통과했고 번들 `main.80c02a45.js`를 배포했다. build/운영 index SHA-256은 `0848be57ac2fe96745c682f61d64fcf1757192b92f2e018e9495b743907e9a59`로 일치한다. PM2 backend와 `ssh`·`tailscaled`·`nginx`·`docker`·`pm2-root`·`cloudflared`는 active, 내부·공개 HTTP와 새 bundle은 200이다.
- 운영 데이터 결과: 기존 25개 identity 중 충돌 없는 21개를 같은 로그인 ID의 `@cresero.com` 주소에 `PLANNED`로 연결했고 4개는 예약어·한글·형식 경계 때문에 `REVIEW_REQUIRED`로 보존했다. 실제 `ACTIVE` 사서함은 0개, provider는 `UNCONFIGURED`, 가입 예약 잔류는 0개다. `verification.20261016`은 사용 가능 주소를 반환하고, `admin`은 예약 주소, `bad_name`은 형식 오류로 실제 API에서 거부됨을 확인했다. Chrome 운영 회원가입 화면에서도 `ui.verify.20261016@cresero.com` 미리보기와 provider 연결 전 주소만 예약된다는 안내를 확인했으며 가입 요청 제출은 하지 않았다. 컴퓨터 제어 캡처는 제어 계층의 Statsig 네트워크 오류로 실패했지만 DOM과 실제 API 결과는 확인했다.

### 2026-10-16 Git 루트 NAS 연결 부트스트랩과 비밀정보 분리

- 사용자 요청: 다른 ChatGPT가 Tailscale 연결 기준을 반복해서 알아내지 않도록 Git 최상단에서 연결 정보를 바로 찾게 하되 비공개로 관리하는 방식을 검토하고 반영한다.
- 결정: Git에는 연결에 필요한 비밀이 아닌 장치 이름, IP, SSH 사용자·alias, live 프로젝트 경로, branch, 실제 검증 명령만 둔다. 저장소가 private이어도 비밀번호, SSH 개인키, Tailscale auth key, API key, 쿠키, 세션 URL, Agent/DPAPI token은 기록하지 않는다. PC별 alias·경로 메모는 Git에서 제외된 `AI_CONNECTION_LOCAL.private.md`에 둘 수 있지만 이 파일에도 credential은 넣지 않는다.
- 구현: 루트 `AI_CONNECTION_BOOTSTRAP.md`에 고정 식별 정보, Tailscale·TCP 22·SSH의 독립 검증 순서, 같은 LAN에서만 쓰는 `192.168.45.30` 대체 경로와 `HostKeyAlias=100.80.39.112`, 보안 승인 경계, 새 대화 시작 순서를 기록했다. `AI_CONNECTION_LOCAL.example.md`와 `.gitignore` 규칙을 추가하고 `AGENTS.md` 필독 목록의 첫 항목으로 연결했다.
- 현재 검증: 이 Windows PC `chan`은 Tailscale `100.88.246.29`로 로그인되어 있다. NAS `chanyoung`(`100.80.39.112`)은 `offline, last seen 35d ago`이고 node key가 만료되어 Tailscale ping과 TCP 22가 실패했다. 같은 LAN `192.168.45.30`으로 host key 검증을 유지한 SSH는 성공했으며 `whoami=limchanyoung`, `hostname=chanyoung`, 기대 branch와 clean NAS worktree를 확인했다.
- 프로젝트 기록: `docs/NAS_PROJECT_LOG.xlsx`의 `Do_Not_Break`, `Feature_Index`, `Relation_Map`, `Patch_Log`, `Request_Archive`, `Network_Config`에 같은 경계와 상태 스냅샷을 추가했다. artifact-tool 재계산·수식 오류 0·전체 문자열 모지바케 검사·신규 행 `??` 검사와 변경 영역 렌더를 통과했다.
- 미완료: NAS Tailscale node key 재인증은 NAS 로컬 Tailscale 로그인 또는 별도 신뢰된 관리 경로가 필요하다. LAN SSH가 현재 작업 경로를 제공하지만 외부 PC의 Tailscale 접속을 대신하지 않는다. 날짜가 있는 상태는 매 작업에서 실제 명령으로 다시 확인한다.

### 2026-10-16 외부 ChatGPT/Codex를 통한 NAS 수정 목적 확인

- 사용자 설명: Git 루트 연결 정보를 둔 목적은 예전처럼 다른 PC의 외부 ChatGPT/Codex를 통해 NAS 서버를 직접 수정하기 위해서다.
- 반영: `AI_CONNECTION_BOOTSTRAP.md`에 외부 작업 환경의 필수 조건을 명시했다. GitHub 저장소 권한, 해당 PC의 Tailscale 로그인과 NAS 도달성, PC별 SSH 키 등록, 터미널·파일·Git 실행 권한이 모두 있어야 실제 수정할 수 있다.
- 시작 방법: 외부 작업 환경이 저장소를 clone한 뒤 `AGENTS.md`와 루트 연결 문서를 먼저 읽고 Tailscale·TCP 22·SSH를 직접 검증하며, NAS live worktree의 branch·dirty 상태와 프로젝트 릴레이를 확인한 뒤 수정하도록 복사용 시작 요청을 추가했다.
- 보안 경계: 일반 웹 채팅은 문서를 읽어도 PC 명령을 실행할 수 없으며 GitHub 권한은 Tailnet·SSH 권한을 자동 부여하지 않는다. 비밀번호·개인키·auth key·token은 계속 Git 밖의 각 도구 보안 저장소에만 둔다.

### 2026-10-16 NAS Tailscale node key 재인증 및 접속 복구

- 사용자 요청: NAS 본체 쪽 Tailscale 재인증이 필요하다는 상태를 확인하고 복구한다.
- 원인 확인: `tailscaled`는 enabled+active였지만 장치 상태가 `Logged out`이고 기존 node key가 만료되어 있었다. NAS 시계와 NTP는 정상이므로 단순 시간 오차가 원인이 아니었다.
- 재인증: LAN SSH로 서비스와 기존 사용자 프로필을 보존한 채 Tailscale 공식 장치 로그인 URL을 열었고, 사용자가 기존 Tailnet 계정 로그인을 완료했다. 비밀번호·쿠키·auth key는 채팅·로그·Git에 저장하지 않았다.
- 복구 검증: NAS 장치 `chanyoung`이 기존 `100.80.39.112`로 Tailnet에 복귀했다. Windows `chan`에서 ping은 direct LAN 경로 약 1ms, TCP 22와 `ssh nas`는 성공했다. SSH에서 `whoami=limchanyoung`, `hostname=chanyoung`, `tailscale ip -4=100.80.39.112`, 기대 branch와 clean worktree를 확인했다. `tailscaled`는 enabled+active이며 backend와 공개 사이트는 HTTP 200, 필수 6개 서비스는 active다.
- DNS 경고: Tailscale health에는 immutable `/etc/resolv.conf`를 변경하지 못한다는 경고가 남아 있다. 현재 파일은 NetworkManager가 만든 통신사 DNS를 사용하고 일반 DNS 조회가 정상이다. 이번 재인증 범위를 벗어나고 기존 네트워크 설정을 깨뜨릴 수 있어 immutable 속성이나 DNS 설정은 변경하지 않았다.
- 문서 갱신: 루트 연결 bootstrap과 다른 PC handoff의 만료 상태를 성공 상태로 교체하고, DNS 경고를 비차단 잔여 항목으로 기록한다. 새 작업은 날짜가 있는 스냅샷을 그대로 믿지 않고 status·ping·TCP 22·SSH를 다시 검사한다.

### 2026-10-16 Cresero 기존 NAS 회원 이전·직원 연결·프로필 이메일

- 사용자 요청: NAS 재인증 후 기존 회원을 Cresero에 연결하고 초기 비밀번호 변경·회원정보 수정이 가능하게 한다. 직원은 `dntdlzz`, `admin`, `cksdudstudy`, `cksdudproject`, `cmoe` 다섯 계정으로 지정했다. NAS 프로필에서 연결 상태·직원 이메일·연결 버튼을 제공하고 Cresero 메일 프로젝트를 준비한다. 서비스 도메인은 추후 결정한다. 비밀번호 원문은 기록하지 않는다.
- 접속 확인: 현재 Windows PC에서 Tailscale ping(DERP relay)과 SSH가 성공했다. NAS 사용자 `limchanyoung`, 호스트 `chanyoung`, 활성 branch와 작업 전 clean 상태를 확인하고 AGENTS·bootstrap·relay·handoff·메모리 정책·워크북의 관련 인증/조직 경계를 읽었다.
- 이전 결과: 기존 승인 회원 25개를 NAS 고유 UID로 Cresero 일반 역할 계정에 이전했다. 아이디·닉네임 충돌은 0개였고 재실행은 25개 모두 기존 연결로 인식해 중복 생성하지 않았다. 기존 한글·예약어 아이디는 이전 경로에서만 보존한다. 임시 관리 키는 시간 제한으로 사용하고 작업 후 두 키 모두 삭제했다. 초기 비밀번호 변경 전 회사 서비스·권한·NAS 티켓 사용은 서버에서 차단한다.
- 직원 연결: 지정 직원 5개만 회사 주소와 기존 NAS UID를 연결했다. NAS `admin`은 그대로 두고 시스템 공용 주소 충돌을 피하는 `staff.admin@cresero.com`을 사용한다. NAS MASTER/MANAGER를 회사 총관리자/관리자로 복사하지 않는다. 기타 20개는 회사 이메일·직원 NAS SSO를 부여하지 않는다.
- NAS 구현: `backend/cresero-provisioner.cjs`와 index 초기화 hook을 추가했다. NAS 가동 시와 30초마다 영구 대기열을 확인하고 검증된 기존 UID 연결 또는 신규 직원 계정을 처리한다. 공통 비밀값은 Cloudflare secret과 NAS root의 `.env`에만 저장했다. 기존 NAS 회원가입·로그인·암호 변경은 유지한다.
- 프로필/연결: TopBar의 내 정보 수정에서 현재 인증된 UID로 중앙 연결 상태를 조회하고 직원 이메일, Cresero 계정 연결/열기, 메일 진입을 표시한다. 연결은 회사 호스트 상태 쿠키에 결속된 2분·일회용 티켓으로 확인한다. 다른 Cresero 회원에 이미 연결된 UID는 닉네임이 같아도 합치지 않는다.
- 메일: `https://cresero.com/mail`에 직원 메일 공간의 초기 화면을 배포했다. 주소는 예약된 상태이며 메일함 메뉴는 비활성이다. 실제 메일 제공자·서비스 도메인·외부 송수신·MFA·SPF/DKIM/DMARC 설정은 미완료다. 기존 메일 제공자 보류 항목을 같은 행에서 갱신했다.
- 백업과 검증: `/home/limchanyoung/msp-backups/cresero-identity-20261016`에 기존 source·회원·조직 데이터와 환경을 제한 권한으로 보존했다. 25개 NAS 회원의 비밀번호·role·Masters/Managers·globalAccess·개인 root가 백업과 동일함을 검증했다. 지정 5개만 Cresero person ID를 가지며 중앙 identity API가 올바른 주소를 반환했다. 실제 직원 로그인에서 초기 변경 필수와 NAS job DONE, 일반 회원 로그인에서 이메일/NAS 작업 없음 확인 후 시험 세션을 로그아웃했다.
- 배포 검사: 회사/NAS 연결 단위 검사 27개 통과(후속 모듈 정합성 검사 8개 추가 재실행), NAS backend 180 pass·6 skip, UI contract 122개, production build 및 PDF.js 호환 검사 통과. 기존 전역 ESLint 이슈 때문에 build는 이전 작업과 동일한 `DISABLE_ESLINT_PLUGIN=true`로 수행했다. NAS build/운영 index 해시 일치, 미인증 profile API 401 확인. 실제 사용자가 비밀번호 변경 후 NAS/Cresero 프로필과 SSO를 클릭하는 최종 사용 검증은 남아 있다.
- 기록: 요청·변경·기능·관계·코드·보안 경계와 기존 메일 제공자 보류 행을 프로젝트 기록표에 반영했다. 기존 셀/수식·시트 순서·표/차트 수·freeze panes 보존과 문자 깨짐 검사, 변경 영역 렌더를 확인했다. 다음 안전 작업은 사용자 실제 프로필/SSO 확인 및 메일 도메인·제공자 선택이다.

### 2026-10-16 Cresero·퀴즈·NAS 전체 회귀 점검과 수정

- 사용자 요청: “ㄴ싹다 돌려봐 이상한점없는지 말이야.” 계정·직원 연결·역할 화면과 기존 퀴즈·NAS 회귀를 점검한다.
- 수정: 회사 정상 로그인 성공 시 실패 제한 카운터를 해제한다. NAS의 직원 명부 초기화 오류를 사용자별로 격리하고 30초 폴링에서 재시도하여 서버 시작을 막지 않는다. 내부 관리자와 외부 고객 운영자 화면을 구분하고 직원 메일 진입을 추가했다. 퀴즈 참여자 계정 API가 외부 출처를 거절하기 전에 요청 본문을 정리하여 다음 요청의 스트림 오류를 해결했다.
- 운영 환경: 앞선 환경 파일 교체 과정에서 .env 소유자가 root로 바뀌어 일반 개발 계정 테스트가 EACCES로 실패했다. limchanyoung 소유자와 0600 권한으로 복구했으며 비밀값은 변경하거나 출력하지 않았다. 이후 설치 helper도 파일 교체 시 기존 uid/gid를 보존하도록 수정했다.
- 검증: 회사/NAS 단위 검사 29/29, NAS 전체 189 pass·6 skip·0 fail, 퀴즈 HTTP 로그인 65·계정 연결/복구 78·QR 98개 통과. 클라이언트/순수 로직 23개 검사 묶음, TypeScript·production build·회사 브라우저 번들, 6역할 메뉴·9페이지 권한 검사 통과. 실제 NAS 로그인 프로필에서 staff.admin@cresero.com과 메일 진입을 확인했다.
- 불변 조건: 기존 25개 NAS 계정 비밀번호·role·Masters/Managers·globalAccess·개인 root가 백업과 동일하다. 지정 5개 직원만 공통 계정에 연결됐고 나머지 직원 연결은 0개다. 명부 API 5명 모두 200, 미인증 프로필 API 401, 운영 index와 build 일치.
- 배포: 회사와 퀴즈 Cloudflare Worker 및 NAS 백엔드 반영 완료. 퀴즈 version 45f9c41a-06f3-484c-80cc-61d0ed4d5cef, 회사 version 81f46551-d9a3-4ea8-bbe5-cefc80e3e8a3. NAS 기존 프런트 번들은 유지한다.
- 남은 한계: 기존 PC의 비공개 입력·암호화 백업·QR 이미지가 필요한 퀴즈 검사 4개는 미실행이다. Google/Meta 개발자 앱과 메일 제공자는 미설정이며 기존 보류 사항을 유지한다. NAS 전원을 실제로 끄지 않고 오프라인 큐·실패 재시도는 자동 검사로 검증했다. 사용자 직접 초기 비밀번호 변경 후 실제 직원 SSO 클릭은 다음 사용 확인 항목이다.
## 2026-10-30 마스터 계정의 NAS 루트 접근 방식 확인

- 사용자 질문: 현재 구조에서 마스터 계정이 NAS 루트 경로에 어떻게 접근하는지 확인했다.
- 코드 기준: 로그인 세션의 JWT만 고정 신뢰하지 않고 요청마다 회원 저장소의 최신 계정을 다시 조회한 뒤 역할과 전체 접근 여부를 정규화한다. `MASTER`, `MANAGER`, `globalAccess` 계정의 웹 파일 API 기준 경로는 `NAS_ROOT`(현재 `/mnt/nas`)이고, 일반 계정은 `/mnt/nas/users/<loginId>`다.
- UI 의미: 마스터가 웹 NAS 파일관리자에서 경로 `/`를 열면 서버의 `/mnt/nas`가 루트로 보인다. 별도의 Linux root 로그인이나 NAS 루트 비밀번호를 사용하는 방식이 아니며 로그인 세션과 서버 역할 검사를 통과한다.
- 개인 공간 분리: 마스터도 개인 quota, 노트 소유권, Windows NAS Drive/PC 동기화는 `/mnt/nas/users/<마스터 loginId>`를 사용한다. 웹 전체 NAS 루트 가시성과 개인 드라이브 소유권·quota를 합치지 않는다.
- 안전 경계: 모든 파일 경로는 선택된 base path 안에서 `resolveInside` 검사를 받고 `../` 탈출이 차단된다. 마스터의 웹 루트 권한을 개인 Drive Agent의 전체 NAS 동기화 권한으로 확대하지 않는다.

## 2026-10-30 마스터 파일관리자 기본 진입 경로를 NAS 루트로 고정

- 사용자 요청: “기본 경로가 루트로 들어가지게 해 그냥”.
- 변경: 마스터가 플랫폼 또는 상단 메뉴의 `파일 관리자`를 열면 이전에 기억한 하위 경로 대신 웹 NAS 루트 `/`에서 시작한다. 브라우저 새로고침과 계정 전환 뒤 서버에 저장된 파일관리자 경로를 복원할 때도 마스터는 `/`를 기본값으로 사용한다.
- 보존 동작: 일반 사용자와 매니저는 기존 계정별 마지막 경로 복원을 유지한다. 업로드 완료 알림, 최근 작업 복구, 특정 폴더 열기처럼 목적지가 명시된 이동은 마스터도 해당 경로를 그대로 연다.
- 권한 경계: 웹 경로 `/`는 서버 권한 검사 뒤 마스터에게 `/mnt/nas`로 해석된다. 개인 quota와 Windows NAS Drive/PC 동기화 루트는 계속 `/mnt/nas/users/<loginId>`이며 전체 NAS 동기화로 확대하지 않는다.
- 코드: `frontend/src/utils/fileManagerEntryPolicy.js`에 진입 정책을 분리하고 `WindowContext`, `ServicePlatform`, `TopBar`에서 공통 적용했다. 회귀 테스트는 마스터 루트 고정, 일반 사용자·매니저 경로 유지, 손상된 저장값의 루트 안전 복귀를 확인한다.
- 검증: 신규 정책과 계정별 경로 테스트 6개가 통과했고 `DISABLE_ESLINT_PLUGIN=true` production build가 성공했다. `git diff --check`도 통과했다.
- 운영 상태: 현재 작업 PC에서 SSH alias `nas`가 없고 `100.80.39.112:22` 직접 연결도 확인되지 않아 NAS 실배포·서비스 재시작은 아직 수행하지 못했다. GitHub 반영 후 NAS 연결 가능한 환경에서 fast-forward, build, `pm2-root` 재시작과 실제 마스터/일반 사용자 진입 회귀를 해야 한다.

## 2026-10-30 Zephyrus G14 노트북 Tailscale 설치·등록

- 사용자 요청: 이 PC에 Tailscale을 설치하고 로그인한 장비 이름을 “제피러스 g14 노트북”으로 설정한다.
- 설치: Windows winget 공식 `Tailscale.Tailscale` 패키지 1.104.4를 설치했다. `Tailscale` Windows 서비스는 `Running`, 시작 유형은 `Automatic`이다.
- 인증: 사용자가 공식 Tailscale 로그인 페이지에서 기존 Tailnet 계정 인증을 완료했다. 비밀번호·OTP·인증 토큰은 기록하거나 대신 입력하지 않았다.
- 장비 이름: Tailscale hostname을 DNS 안전 형식인 `zephyrus-g14-laptop`으로 설정했다. 이 PC의 Tailscale IPv4는 `100.86.38.22`, DNSName은 `zephyrus-g14-laptop.tailf3e023.ts.net`, online 상태다. Windows 자체 컴퓨터 이름은 변경하지 않았다.
- NAS 연결: `chanyoung`(`100.80.39.112`) Tailscale ping은 DERP(tok) 경유로 성공했다. direct 경로는 아직 성립하지 않았지만 Tailnet 도달성은 복구됐다.
- SSH 상태: NAS TCP/SSH까지 접근했으나 이 새 PC의 known_hosts에 NAS host key가 없어 `Host key verification failed`로 중단했다. host key 검증을 끄지 않았으며, 실제 지문 확인·신뢰 등록과 SSH 공개키/alias 구성이 끝나기 전에는 배포하지 않는다.
- 남은 작업: NAS host fingerprint를 신뢰된 기존 PC 또는 NAS 콘솔에서 대조해 등록한 뒤 `ssh nas`, NAS worktree 상태, 서비스 상태를 확인하고 `29021d1`을 fast-forward 배포한다.

## 2026-10-30 Zephyrus G14 SSH 준비와 서버 공개키 등록 대기

- 사용자 요청: 앞서 정리한 NAS SSH alias 구성, Git 반영, build·재시작·역할별 검증을 전부 진행한다.
- 로컬 완료: NAS ED25519 지문 `SHA256:/Ao8GzMVi9U20b8TFJya2s9MMq3PUdln42KyPKXzJ2E`를 사용자의 승인에 따라 `known_hosts`에 등록했다. 이 노트북 전용 ED25519 키를 생성했고 fingerprint는 `SHA256:/yS8T5iWaLLUmMUAadIkUoTM8pUKh/EtcE5Hh5Fkfrw`다. 개인키 원문은 기록·Git·채팅에 노출하지 않는다.
- alias: 사용자 로컬 `~/.ssh/config`에 `nas` → `100.80.39.112`, 사용자 `limchanyoung`, 전용 `id_ed25519`, `IdentitiesOnly yes`, `HostKeyAlias 100.80.39.112`를 구성했다.
- 차단 확인: 일반 SSH는 `Permission denied (publickey)`, 비밀번호·keyboard-interactive도 서버가 허용하지 않는다. Tailscale SSH 서버도 활성화되어 있지 않아 조정 서버의 SSH host key를 찾지 못한다. SMB와 웹 파일 API는 `/home/limchanyoung/.ssh/authorized_keys`를 안전하게 수정할 경로가 아니다.
- 필요한 1회 작업: NAS 로컬 콘솔 또는 이미 승인된 기존 PC에서 이 노트북 공개키 `ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIF4yPaJUmiUXQ9JEwciYG56xJr9pCJpn0lkr3XrkZ+ID zephyrus-g14-laptop`을 `~/.ssh/authorized_keys`에 중복 없이 추가해야 한다.
- 다음 자동 작업: 공개키 등록 직후 `ssh nas` 연결, NAS worktree dirty 상태 보존 확인, `895e359` fast-forward, frontend build, `pm2-root` 재시작·save, 필수 서비스와 공개 HTTP, MASTER 루트·USER 개인 루트·명시적 폴더 이동 회귀를 수행한다.

## 2026-10-30 Zephyrus G14 NAS SSH 공개키 등록 완료

- 사용자 요청: G14의 외부 Codex가 보고한 key-only SSH 차단을 현재 신뢰 PC에서 해소한다.
- 대상 확인: Tailnet에서 현재 G14는 `zephyrus-g14-laptop` / `100.86.38.22`로 온라인이며 ping은 DERP 이후 direct 약 11ms로 성공했다. 예전 `limchanyoung` / `100.72.86.10`은 오프라인이므로 대상에서 제외했다.
- 키 검증: 원격 릴레이에 기록된 G14 전용 ED25519 공개키를 `ssh-keygen`으로 검증했고 fingerprint가 G14 보고값 `SHA256:/yS8T5iWaLLUmMUAadIkUoTM8pUKh/EtcE5Hh5Fkfrw`와 정확히 일치했다. 개인키는 조회·복사·전송하지 않았다.
- 서버 반영: 기존 `authorized_keys`를 제한 권한 백업으로 보존한 뒤 공개키 한 줄을 lock 안에서 중복 없이 추가했다. 등록 결과는 `added`, exact match 1개이며 키 수는 3개에서 4개가 됐다. `~/.ssh` 700과 `authorized_keys` 600을 유지했고 비밀번호 SSH·Tailscale SSH를 활성화하지 않았다.
- 남은 검증: G14 자체에서 `ssh nas "whoami && hostname"`을 다시 실행해야 실제 개인키 서명 성공이 확정된다. 성공 후 외부 Codex는 NAS worktree의 원격 신규 커밋과 dirty 상태를 보존해 fast-forward·build·재시작·역할별 회귀를 이어간다.

## 2026-10-30 G14 재접속 보장 범위와 새 PC 보안 경계 확인

- 사용자 질문: Git에 다시는 같은 SSH 오류가 발생하지 않고 바로 작업할 수 있도록 남겼는지 확인했다.
- G14 현재 보장: 원격 브랜치 `3475650`에는 루트 bootstrap, PC별 키 필요 조건, G14 등록 완료 기록과 재검증 명령이 있다. NAS `authorized_keys`의 G14 공개키 exact match는 1개이고 `~/.ssh` 700, `authorized_keys` 600, `ssh`·`tailscaled` active를 다시 확인했다. G14의 개인키와 SSH config가 유지되는 한 새 Codex 대화도 `AGENTS.md`와 bootstrap을 읽고 바로 `ssh nas`를 재검증할 수 있다.
- 보장할 수 없는 경우: Windows 재설치, 사용자 프로필 삭제, G14 개인키 삭제·교체, Tailscale 로그아웃·node key 만료, NAS `authorized_keys` 삭제가 발생하면 다시 1회 등록이 필요하다. Git에 개인키를 넣어 이 경계를 없애는 것은 금지한다.
- 새 PC 원칙: Git은 절차·주소·공개 상태만 전달하며 새 PC 인증 권한을 자동 발급하지 않는다. 새 PC마다 전용 키를 생성하고 신뢰된 기존 PC 또는 NAS 콘솔에서 공개키만 등록한다. 비밀번호 SSH나 host key 검증 해제로 자동화를 가장하지 않는다.

## 2026-10-30 새 개발 PC의 SSH 자동 연결 구조 결정

- 사용자 요청: 새 PC에서 Git과 Codex로 프로젝트를 열 때마다 기존 신뢰 PC에서 SSH 공개키를 대신 등록하지 않아도 자동으로 NAS 작업을 이어갈 수 있게 한다.
- 현재 확인: NAS Tailscale `1.104.1`, `tailscaled`와 일반 `ssh` 서비스는 active이며 Tailscale 설정의 `RunSSH`는 `false`다. 따라서 현재는 기존 문서대로 PC별 공개키를 `authorized_keys`에 등록해야 한다.
- 보안 판단: Git 저장소의 공개키 목록을 서버가 감시해 자동 등록하는 방식은 GitHub/저장소 권한 탈취가 곧 NAS 셸 권한 탈취로 이어지므로 채택하지 않는다. 개인키·auth key·장기 등록 토큰도 Git에 저장하지 않는다.
- 채택 구조: NAS에서 Tailscale SSH를 활성화하고 Tailnet 정책에서 승인된 사용자 또는 개발 장치만 `chanyoung`의 `limchanyoung` 계정으로 접속하도록 제한한다. 새 PC는 Tailscale 로그인과 필요한 장치 승인 후 Git clone·Codex 실행만으로 `ssh nas`를 사용할 수 있게 한다. 기존 OpenSSH 공개키 경로는 장애 복구용으로 유지한다.
- 공식 조건 확인: 대상 NAS의 `tailscale set --ssh`와 Tailnet의 네트워크 접근 정책 및 SSH 접근 규칙이 모두 필요하다. 고위험 접속은 `check` 규칙으로 재인증 주기를 적용할 수 있고, 장치 승인을 켜면 미승인 새 장치는 Tailnet 트래픽을 송수신할 수 없다.
- 미완료: Tailnet 관리자 로그인 화면에서 현재 정책과 장치 승인 설정을 아직 확인하지 못했으므로 `tailscale set --ssh`를 실행하지 않았다. 정책보다 서버 기능을 먼저 켜면 현재 Tailscale IP의 SSH 연결이 중단될 수 있어 기존 접속을 보존했다.
- 기록 동기화: 이 결정과 현재 확인 결과를 활성 브랜치에 커밋하고 GitHub 원격에 반영했다. 로컬과 원격 브랜치가 같은 커밋을 가리키는지 다시 확인했다.
- 다음 안전 조치: 사용자가 Tailscale 관리자 로그인을 완료하면 현재 ACL/SSH 정책과 장치 승인 상태를 읽고, 대상과 OS 사용자를 최소 범위로 제한한 정책을 적용한 뒤 NAS에서 Tailscale SSH를 활성화한다. 이후 현재 PC와 G14에서 새 개인키 없이 접속 가능한지, 기존 공개키 SSH 복구 경로가 유지되는지 검증한다.

## 2026-10-30 마스터 파일관리자 루트 기본 진입 운영 배포 완료

- 사용자 요청: 다른 신뢰 PC에서 Git에 반영한 SSH 등록 기록을 자세히 읽고, G14에서 보류된 배포·검증을 재개한다.
- SSH 복구: G14의 `ssh nas`가 공개키 인증으로 성공했다. 원격 사용자는 `limchanyoung`, 호스트는 `chanyoung`이며 NAS worktree는 작업 전 clean이었다.
- Git 반영: NAS branch를 `8549065`에서 원격 `cc81a95`까지 `--ff-only`로 갱신했다. `29021d1`의 마스터 기본 루트 정책과 뒤따른 SSH relay 문서가 모두 포함됐다.
- 검증: 프런트 `fileManagerEntryPolicy`·계정별 경로 테스트 6개, UI contract 124 source, `DISABLE_ESLINT_PLUGIN=true` production build와 react-pdf/PDF.js 9.2.1/4.8.69 호환 검사가 통과했다. backend 저장공간·hardlink 경계 테스트 7개도 통과했다.
- 배포: 기존 `/var/www/html`과 새 build를 `/home/limchanyoung/msp-backups/master-root-entry-20261030-predeploy`에 보존한 뒤 새 build를 운영 정적 경로에 동기화했다. build와 운영 `index.html` SHA-256은 `4dc9ab63638cd9998a637b75099c88082b4dc4ee091887982e9d0638712325a2`로 일치하고 운영 bundle은 `main.1a342207.js`다.
- 서비스: `msp-backend`를 재시작하고 `sudo pm2 save`를 실행했다. PM2 online, `ssh/tailscaled/nginx/docker/pm2-root/cloudflared` 6개 서비스 모두 enabled+active, localhost 3030과 공개 HTTPS 모두 200이다.
- 실화면: 현재 로그인된 마스터 웹 NAS에서 `서버 전체 저장소 /`와 NAS 루트 항목을 확인했다. `users` 하위 폴더를 연 뒤 상단 `파일 관리자` 버튼을 누르면 다시 `/`로 돌아왔다. 일반 사용자·매니저의 기억 경로와 개인 quota·Windows Drive 루트는 정책과 서버 테스트로 그대로 유지된다.
- 완료 상태: `PENDING-MASTER-ROOT-DEPLOY-20261030`은 운영 배포·실화면 검증 완료로 닫는다. Tailscale SSH 자동 연결 구조 검토는 별도 보안 작업이며 이번 기능 완료 조건이 아니다.

## 2026-10-30 계정별 파일 작업공간 전환·저장공간 상태 운영 반영

- 사용자 요청: 저장공간 바로가리가 새 창을 여는 방식이 아니라 중앙 `파일 작업공간`을 on/off 선택처럼 전환해야 한다. 마스터 외 계정도 `내 계정공간`과 `현재 경로 사용량`이 보이고 자기 계정공간이 기본값이어야 한다.
- 선행 구현 정정: 직전 `16e3163`은 마스터용 `내 저장공간 이동`·`전체 경로로 이동`을 추가했지만 window 모드에서는 `openFolderWindow`로 부동 폴더 창을 열었다. 이번 요구와 달라 `02730b1`에서 별도 창 생성 분기를 제거하고 중앙 `fileManagerPath` 전환으로 통일했다.
- UI 동작: 모든 역할의 Storage 블록에 `내 계정공간` 사용량과 선택 버튼을 표시한다. 현재 선택 중이면 `계정공간 표시 중`으로 보인다. `현재 경로 사용량`은 중앙 작업공간 경로와 실제 경로 문자열을 표시한다. MASTER만 `전체 경로 표시/표시 중` 버튼을 본다. 버튼은 폴더 창을 만들지 않고 중앙 항목 목록·검색 대상·업로드/드롭 대상·동기화 폴링·사용량 조회를 함께 전환한다.
- 역할별 기본값: MASTER는 기존 사용자 요청대로 전체 NAS 웹 루트 `/`가 기본이다. MASTER도 `내 계정공간`을 누르면 `/users/<loginId>`로 전환할 수 있다. MANAGER 또는 `globalAccess` 계정은 전체 루트 권한이 있더라도 기본 파일 작업공간은 `/users/<loginId>`다. 일반 USER의 `/`는 서버에서 해당 사용자의 개인 root로 해석되므로 다른 계정 공간을 노출하지 않는다.
- 계정 전환: `nas:user-updated`와 storage 변경을 구독해 현재 사용자, 역할별 버튼, 기본 경로, 저장공간 요약을 다시 평가한다. 다른 권한 계정으로 바뀌었을 때 이전 계정의 전체 경로 상태나 사용량을 유지하지 않는다.
- 보안 경계: 서버 API·`resolveInside`·최신 계정 role 검사는 변경하지 않았다. 웹 파일 작업공간 전환을 개인 quota 또는 Windows NAS Drive 동기화 root의 전체 NAS 접근으로 확대하지 않는다. MASTER 전용 전체 경로 UI도 서버가 허용한 세션에서만 의미가 있다.
- 검증: 로컬과 NAS에서 정책 검사 5개, UI contract 124 source, production build와 react-pdf/PDF.js 호환 검사가 통과했다. NAS는 clean worktree에서 `02730b1`로 `--ff-only` 갱신했다. build/운영 index SHA-256은 `ffcb70e9f51778cecd70107eaf93daa067117e1534076b66e01437712714d264`, 운영 bundle은 `main.4c0081c3.js`다. PM2 `msp-backend` online, 필수 6서비스 enabled+active, localhost 3030과 공개 HTTPS 모두 200이다.
- 배포/복구: 기존 운영 정적 파일은 `/home/limchanyoung/msp-backups/file-workspace-toggle-20261030-predeploy/live`에 보존했다. backend 변경은 없어 PM2 재시작은 하지 않았다. 역할별 실제 브라우저 클릭 확인은 다음 사용자 세션에서 할 수 있으나 정책·UI 계약·build·운영 배포 검증은 완료했다.
- 기록: `NAS_PROJECT_LOG.xlsx`의 Do_Not_Break, Feature_Index, Relation_Map, Code_Map을 최신 정책으로 갱신하고 Patch_Log, Request_Archive, Generated_Check에 요청·원인·수정·검증을 추가했다. 한글 교체문자와 수식 오류가 없고 변경 행 렌더를 확인했다.
## 2026-10-31 NAS의 `엄마` 폴더 검색

- 사용자 요청: NAS 어딘가에 있는 `엄마` 폴더를 찾는다.
- 연결 확인: 첫 `ssh nas`는 8초 타임아웃이었으나 Tailscale 상태에서 NAS `chanyoung`은 online/direct였고, Tailscale IP와 LAN IP의 TCP 22가 모두 성공했다. 재시도한 SSH에서 `limchanyoung@chanyoung` 연결이 정상화됐다.
- 검색 범위: 실제 NAS 데이터 루트 `/mnt/nas` 전체에서 디렉터리명과 파일명을 Unicode NFC 정규화 후 `엄마`, `어머니`, `mom`, `mother`, `mama`로 검사했다. `.nas_trash`와 `.agent_trash`, `.nas_trash/*/meta.json`의 원래 경로 기록도 함께 확인했다.
- 결과: 이름에 `엄마` 또는 `어머니`가 들어간 폴더와 삭제 메타데이터는 없었다. `mothermodspack`은 게임 Mods 경로라 요청 대상과 무관해 보인다. `cksdudbackup/아빠 노래` 아래에서 `엄마엄마`, `울 엄마`, `어머니`가 파일명에 포함된 음악 파일 6개를 확인했지만 상위 폴더 이름은 `엄마`가 아니다.
- 변경 여부: 파일 이동·복구·삭제·이름 변경은 수행하지 않았다.
- 다음 안전 조치: 사용자가 계정명, 파일 종류, 대략적인 시기 또는 폴더 안에 있던 파일 한 개를 알려주면 해당 단서로 내용·확장자·시간대 기준 검색을 좁힌다.

## 2026-10-31 가족 계정 정보 파일 후속 검색

- 사용자 보충: 찾는 대상은 가족의 계정 정보가 들어 있는 파일이다.
- 검색 방식: `/mnt/nas`의 일반 텍스트와 Office/HWPX 압축 문서 내부에서 가족 호칭과 계정·아이디·로그인·비밀번호 단서를 함께 검사하고, 파일명 자체가 계정 정보를 암시하는 문서도 별도로 확인했다. 채팅 JSONL 후보는 실제 메시지가 짧은 호칭 질문뿐이고 첨부가 없어 오탐으로 제외했다.
- 결과: 정리된 과거 자료의 개인 폴더에서 72바이트·3줄짜리 텍스트 파일을 확인했다. 안전 분류상 계정 식별자, 이메일, 비밀번호 형식이 모두 포함되어 있어 사용자가 설명한 대상일 가능성이 높다. 같은 자료군의 다른 비밀번호 파일은 0바이트여서 제외했다.
- 보안 처리: 실제 개인 이름, 상세 경로, 계정값, 이메일, 비밀번호는 릴레이·Git·채팅에 복사하지 않았다. 파일 내용 변경·이동·삭제도 수행하지 않았다.

## 2026-11-01 새 컴퓨터 GPT의 Git 인수인계 실제 확인

- 사용자 질문: 다른 컴퓨터의 GPT가 GitHub에 올라간 프로젝트 기록을 알아서 확인하고 이어서 작업하는지 확인했다.
- 실제 확인: 새 Windows PC 작업공간에 `NAS_dev` 저장소가 `cleanup/git-tracking-2026-06-08` 브랜치로 준비되어 있었고, GPT가 `AGENTS.md`와 `docs/AI_MUST_READ_OTHER_PC_TAILSCALE_HANDOFF.md`를 읽어 NAS 주소·SSH 사용자·live 경로·필독 절차를 파악했다.
- Tailscale 확인: 새 PC `zephyrus-g14-laptop`은 같은 Tailnet에 `100.86.38.22`로 연결되어 있다. NAS `chanyoung`(`100.80.39.112`)은 확인 시점에 offline(last seen 약 10시간 전)이어서 SSH는 timeout이었다.
- 결론: Codex가 저장소와 터미널에 접근할 수 있고 최초 시작 프롬프트를 전달받으면 Git의 필독 문서를 기준으로 자동 인수인계한다. 단, NAS 전원·Tailnet 로그인·새 장치 SSH 권한 같은 외부 상태와 권한은 Git 문서가 대신 부여하지 않는다.

## 2026-11-01 Debian OS 저장장치 사용량 조회 시도

- 사용자 요청: NAS 본체에서 Debian OS가 설치된 저장장치의 현재 사용 용량을 조회한다.
- 실시간 확인 결과: Tailscale에서 NAS `chanyoung`(`100.80.39.112`)은 약 10시간 전부터 offline이었고 SSH TCP 22는 timeout, 공개 `https://filemanager-nas.com`도 Cloudflare 530을 반환했다. 따라서 현재 시점의 `df` 값을 실시간으로 확정하지 않았다.
- 최근 기록 참고값: 2026-09-06 확인 당시 OS 디스크는 Seagate FireCuda 520 2TB의 `/dev/nvme1n1p2` ext4(`/`)였으며 `df -h` 기준 총 1.8TiB, 사용 155GiB, 여유 1.6TiB, 사용률 9%였다. EFI 512MiB와 swap 977MiB는 별도다.
- 다음 안전 조치: NAS 전원을 켠 뒤 `df -hT /`, `findmnt /`, `lsblk`를 다시 실행해 최신 사용량을 보고한다. 과거 참고값을 현재값으로 표시하지 않는다.

## 2026-11-01 Debian OS 디스크 2TB→1TB 축소 가능성

- 사용자 질문: Debian OS가 설치된 2TB 저장장치를 1TB SSD로 낮춰도 괜찮은지 확인한다.
- 판단: 최근 기록의 OS 사용량 약 155GiB라면 1TB SSD의 실사용 용량 약 931GiB에 충분히 들어간다. NAS 사용자 데이터는 별도 `/dev/nvme0n1p1`의 `/mnt/nas`에 있으므로 OS 디스크만 교체하면 데이터 디스크 용량은 그대로다.
- 중요한 제약: 현재 OS ext4 파티션 `/dev/nvme1n1p2` 자체는 약 1.8TiB이므로 사용 데이터가 적더라도 1TB 대상에 whole-disk 복제를 바로 할 수 없다. 오프라인 Live USB에서 파일시스템 검사 후 ext4와 파티션을 대상보다 작게 축소하거나, 새 1TB에 Debian을 설치한 뒤 파일 단위로 이전해야 한다.
- 안전 절차: 복제 전 최신 `df/lsblk/findmnt/fstab` 확인과 별도 백업, 서비스 종료·오프라인 복제, 첫 부팅 시 원본 2TB 분리, EFI/GRUB 부팅 및 `/`, `/mnt/nas`, Docker, PM2, Tailscale, nginx, cloudflared 검증이 필요하다. 원본과 복제본을 같은 UUID 상태로 동시에 연결하지 않는다.

## 2026-11-01 OS SSD와 사용자 데이터 SSD 경계 재확인

- 사용자 요청: OS가 설치된 SSD에 사용자의 데이터가 들어 있지 않은지 확인하고 디스크 교체 판단으로 기억한다.
- 확인된 정상 경계: 실제 업로드 파일, 계정별 파일 root, backup, upload/Agent incoming·임시 저장소는 Crucial 2TB 데이터 SSD `/dev/nvme0n1p1`의 `/mnt/nas`에 있다. `NAS_ROOT=/mnt/nas`이며 일반 계정 파일은 `/mnt/nas/users/<loginId>`를 기준으로 한다.
- OS SSD 내용: Seagate 2TB `/dev/nvme1n1p2`의 `/`에는 Debian OS, 프로젝트 checkout, frontend 배포본, Docker, PM2, 시스템 로그가 있다. 또한 계정 원장·권한·채팅/알림·장치 관계 등 backend 메타데이터와 설정, 일부 Docker volume/cache가 있을 수 있으므로 “사용자와 관련된 정보가 전혀 없다”고 보아서는 안 된다.
- 결론: 정상 운영 경로 기준으로 사용자가 업로드한 원본 파일은 OS SSD에 저장하지 않는다. 그러나 서비스와 계정 상태를 완전히 보존하려면 OS SSD도 전체 복제해야 하며, 복제 완료·부팅·서비스·`/mnt/nas` 마운트 검증 전에는 원본 OS SSD를 초기화하거나 폐기하지 않는다.
- 교체 직전 재검증: NAS 전원을 켠 뒤 `findmnt`, `df`, `lsblk`, `NAS_ROOT`, backend data 위치, Docker volume·bind mount, `/mnt/nas` 밖의 대용량/사용자 파일과 symlink를 읽기 전용으로 감사한다.

## 2026-11-02 한컴오피스 한글 설치 파일 검색

- 사용자 요청: NAS 저장장치에 한컴오피스 한글 설치 파일이 있는지 확인한다.
- 실제 확인: NAS `chanyoung`에 SSH로 접속해 데이터 SSD의 실제 마운트 `/mnt/nas` 전체를 읽기 전용으로 검색했다. `한글`, `한컴`, `Hancom`, `HOffice`, `HWP`가 이름이나 경로에 들어간 실행 파일·MSI·ISO·ZIP·7Z·RAR은 발견되지 않았다.
- 설치형 파일 대조: `/mnt/nas` 안의 `.exe`, `.msi`, `.iso`는 총 14개였고 Adobe Acrobat ISO, 자체 제작 프로그램 설치기, NAS Drive 설치기, 게임 보조 도구 등이었다. 한컴오피스/한글 설치기로 식별되는 항목은 없었다.
- 문서 구분: `.hwp`와 `.hwpx` 문서 파일은 여러 계정·백업·정리 폴더에 존재한다. 이는 한글 문서이며 프로그램 설치 파일이 아니다.
- 변경 여부: 파일을 열어 실행하거나 이동·삭제·변경하지 않았다. 일반적인 확장자와 파일명 기준 결과이며, 무관한 이름의 암호화 압축 파일 내부까지 해제해 검사하지는 않았다.

## 2026-11-05 512GB NVMe를 이용한 NAS 저장소 이주 계획 검토

- 사용자 요청: 노트북에 인식시킨 512GB NVMe를 중간 저장장치로 사용할 때 무엇을 옮기는 편이 안전한지, NAS를 완전하게 이전할 수 있는지 판단한다.
- Windows 실측: 노트북 내부 1TB NVMe의 C:는 953.66GiB 중 483.52GiB를 사용한다. USB JMicron 어댑터의 512GB급 NVMe는 Windows에서 465.76GiB 물리 용량, E: 464.30GiB로 인식되고 사용 0.11GiB·여유 464.19GiB다. EFI·복구 파티션이 있으나 E:에는 System Volume Information 외 사용자 파일이 보이지 않았다.
- 용량 결론: 512GB NVMe는 현재 노트북 C:의 사용량보다 작아서 노트북 전체의 무압축 완전 복제본을 담을 수 없고, 노트북과 NAS를 동시에 담는 그릇으로 사용하면 안 된다. NAS 부팅 후 2026-11-05 실측값은 OS root 183,358,287,872바이트(약 170.8GiB), 데이터 `/mnt/nas` 96,333,647,872바이트(약 89.7GiB), 합계 약 260.5GiB다. E: 여유 약 464.2GiB보다 약 203.7GiB 작으므로 Clonezilla/partclone의 사용 블록 기반 이미지 두 개는 현재 용량상 저장 가능하다. 2TB 디스크 두 개의 섹터 단위 RAW 이미지는 들어가지 않는다.
- 권장 역할: 512GB NVMe는 NAS 이주 전의 독립 복구본 저장소로만 사용한다. 기존 Crucial 2TB 데이터 SSD `/mnt/nas`는 이동하지 않고 그대로 보존하며, Seagate 2TB OS SSD만 새 1TB 대상으로 이전한다. 노트북 내부 SSD는 이번 NAS 이주와 분리한다.
- 완전 이전 조건: 단순 파일 복사가 아니라 서비스 쓰기를 멈춘 오프라인 상태에서 Clonezilla/partclone 이미지 또는 `rsync -aHAX --numeric-ids`와 부트로더·파티션·UUID 기록을 함께 보존해야 한다. 기존 root ext4 파티션은 약 1.8TiB라 1TB 대상에 whole-disk 직복제할 수 없으므로 먼저 오프라인 축소하거나 새 1TB에 설치 후 메타데이터 보존 복원을 해야 한다.
- 첫 부팅 안전선: 원본 OS SSD를 분리한 상태로 새 SSD만 부팅한다. 현재 `/etc/fstab`은 root, EFI, `/mnt/nas`를 모두 UUID로 지정해 장치명 의존 위험은 이미 줄어 있다. 그래도 `/mnt/nas`, GRUB, Docker/OnlyOffice, PM2, nginx, cloudflared, Tailscale, 계정·권한·업로드·Windows 동기화를 검증하기 전에는 원본 OS SSD를 지우지 않는다. 복제 UUID가 같은 두 OS SSD를 동시에 연결하지 않는다.
- 운영 재확인: 두 ext4 마운트는 정상이며 `NAS_ROOT=/mnt/nas`다. Docker는 active container 1개, image 6.52GB, volume 106.7MB 수준이고, `ssh`, `tailscaled`, `nginx`, `docker`, `pm2-root`, `cloudflared`는 모두 active, `msp-backend`는 online이었다. NAS Git worktree도 기대 브랜치에서 clean이었다.
- 다음 안전 조치: 512GB NVMe의 기존 EFI·복구 파티션이 더 이상 필요 없는지 사용자가 확인한 뒤 백업 저장 형식과 파일시스템을 확정한다. 그 전에는 포맷하지 않는다. 실제 백업에서는 이미지 생성 후 무결성 검사와 SHA-256 manifest를 만들고, 새 1TB OS SSD 부팅 검증까지 원본 2TB OS SSD와 2TB 데이터 SSD를 보존한다.

## 2026-11-05 NAS 2TB OS SSD를 1TB로 이전하는 권장 순서

- 사용자 질문: 512GB NVMe를 중간 저장소로 사용하는 NAS 이주의 구체적인 순서와 방법을 정한다.
- 1단계 백업: 512GB NVMe의 E: 기존 자료 필요 여부를 먼저 확인한다. 포맷은 필수가 아니며 현재 NTFS E:를 Clonezilla `device-image/local_dev` 저장소로 사용할 수 있다. NAS를 Clonezilla Live로 부팅하고 모델·용량으로 디스크를 식별해 Seagate FireCuda 520 2TB OS 디스크와 Crucial P3 2TB 데이터 디스크를 각각 사용 블록 기반 `savedisk` 이미지로 저장한다. 두 이미지에 Clonezilla 내장 image check와 별도 SHA-256 manifest를 적용한다. 실행 중인 Debian에서 root를 통파일 복제하지 않는다.
- 2단계 물리 보호: 백업 검증 후 NAS를 완전히 종료한다. Crucial 2TB 데이터 SSD는 분리해 오선택을 막는다. 새 1TB OS SSD, 기존 Seagate 2TB OS SSD, Live USB만 연결한다. 장치명 `nvme0n1/nvme1n1`은 슬롯에 따라 바뀔 수 있으므로 모델과 실제 용량으로만 원본·대상을 판별한다.
- 3단계 대상 구성: Live 환경에서 새 1TB를 GPT로 초기화하고 EFI 512MiB FAT32, swap 약 2GiB, 나머지 ext4 root로 구성한다. 기존 OS root는 읽기 전용으로 mount하고 새 root는 별도 mount한다. `rsync -aHAXS --numeric-ids --one-file-system`으로 소유권, ACL, xattr, hardlink, sparse file을 보존해 새 root로 복사한다. `/dev`, `/proc`, `/sys`, `/run`, `/tmp`, `/mnt`, `/media` 같은 가상·외부 mount는 복사 대상에서 제외한다.
- 4단계 부팅 구성: 새 EFI를 `/boot/efi`에 mount하고 bind mount 후 chroot에서 GRUB를 새 1TB 디스크에 설치한다. `update-initramfs`와 `update-grub`를 실행한다. 새 root·EFI·swap UUID를 `/etc/fstab`에 반영하고 데이터 SSD UUID `5d6f2c61-121b-4ce1-afdb-37d0daf49941`의 `/mnt/nas` 항목은 유지한다.
- 5단계 첫 부팅: NAS를 종료하고 기존 2TB OS SSD를 분리한 뒤 새 1TB OS SSD와 원래 Crucial 2TB 데이터 SSD만 연결한다. 새 SSD로 부팅해 `/`, `/boot/efi`, `/mnt/nas`, swap, 네트워크, Docker/OnlyOffice, PM2, nginx, cloudflared, Tailscale과 공개 사이트를 확인한다.
- 6단계 서비스 회귀: 계정 로그인·역할·quota, 사용자 파일 조회/검색/업로드/다운로드, 공유 링크, Office/HWP, Windows NAS Drive 동기화, 재부팅 후 자동 시작을 표본 계정으로 검증한다. 데이터 수량과 대표 파일 SHA-256도 이전 전 manifest와 대조한다.
- 롤백: 하나라도 실패하면 새 SSD를 수정해 억지로 운영하지 않고 전원을 끈 뒤 원본 2TB OS SSD와 원래 데이터 SSD 조합으로 복귀한다. 새 환경이 여러 차례 재부팅과 실제 사용을 통과할 때까지 원본 OS SSD와 512GB 이미지 백업을 지우지 않는다. 같은 UUID를 가진 원본·복제 OS SSD를 동시에 연결하지 않는다.

## 2026-11-05 NAS SSD 이주의 원격 수행 가능 범위

- 사용자 질문: 현재 Codex가 이주 작업을 직접 수행할 수 있는지 확인한다.
- 직접 수행 가능: Windows와 NAS의 디스크 식별·용량 재검증, 512GB 백업 저장소 준비, NAS 설정·파일 백업과 hash 검증, 새 SSD 복원 명령, fstab·GRUB·서비스 설정, 부팅 후 마운트·Docker·PM2·네트워크·웹·계정·파일·동기화 검증과 릴레이 기록은 도구 접속이 유지되는 범위에서 Codex가 수행할 수 있다.
- 사용자 물리 작업: SSD를 노트북/NAS에 장착·분리하거나 슬롯을 바꾸는 일, NAS 전원 조작, BIOS/UEFI에서 Live USB를 선택하는 일은 사용자가 직접 해야 한다. Live 환경에 SSH가 준비되지 않으면 그 구간의 화면 선택도 사용자가 안내에 따라 수행해야 한다.
- 안전 경계: 대용량 백업·서비스 중지·디스크 포맷·파티션 작성은 단순 질문만으로 시작하지 않는다. 실제 시작 요청 후에도 원본·대상 모델과 용량을 다시 확인하고 원본 디스크를 쓰기 대상으로 선택하지 않는다.

## 2026-11-05 512GB 부팅 가능 NAS OS 복제 진행 중

- 사용자 승인: 사용자가 이주 시작을 요청하고 512GB NVMe를 USB 어댑터로 NAS에 직접 연결했다. 기존 Windows 복구·EFI·NTFS 파티션이 삭제된다는 경계를 앞서 확인했다.
- 대상 식별: `/dev/disk/by-id/usb-JMicron_Tech_DD56419883ACD-0:0`이 `/dev/sda`, 500,107,862,016바이트, serial `DD56419883ACD`로 확인됐다. 기존 Seagate FireCuda 520 2TB OS와 Crucial P3 2TB 데이터 SSD는 별도 모델·serial·2TB 용량과 활성 mount로 재확인했다.
- 대상 구성: 512GB에 GPT, EFI 512MiB FAT32(`A2AC-AA0C`), root 463.3GiB ext4(`528bad20-a641-4d29-9e51-cddaaf73eabe`), swap 2GiB(`ac4ca915-d45b-472d-973b-4989a1e47eb9`)를 생성했다. 기존 2TB 두 디스크의 파티션·파일시스템은 변경하지 않았다.
- 진행 상태: live NAS의 root를 `rsync -aHAXS --numeric-ids --one-file-system`으로 대상 root에 1차 복사 중이다. `/mnt/nas`와 가상 mount는 제외해 사용자 데이터 SSD를 복제본 안으로 중복 복사하지 않는다. 중복으로 남은 rsync를 정리한 뒤 transient systemd 단일 작업 `nas-os-clone-rsync.service`로 재개했다.
- 자동 후속: `nas-os-clone-finalize-wait.service`가 1차 복사 종료를 기다린다. 성공 후 cloudflared/nginx/pm2-root/docker를 잠시 정지하고 최종 rsync, EFI 복사, 새 root·EFI·swap UUID의 clone fstab 반영, GRUB removable UEFI 설치, initramfs/grub 갱신, e2fsck/fsck.vfat를 수행한 뒤 서비스를 다시 시작하도록 구성했다. 실패 또는 중단 시 trap이 서비스를 재가동한다.
- 현재 검증: 512GB root에 약 18GiB가 복사됐고 두 작업 unit은 active다. 원본 서비스 6개는 active, backend는 HTTP 200이며 메모리 available 약 18GiB다. 자동 후속을 잘못 즉시 시작한 첫 시도는 바로 중단했고 cloudflared를 재시작해 내부·공개 HTTP 200을 복구했다.
- 미완료/주의: 복사와 부팅 파일 생성은 아직 완료되지 않았다. SSD와 서버 전원을 분리하지 않는다. systemd unit 결과, 새 filesystem 검사, 서비스 재가동, target mount 검증이 끝난 뒤에만 종료하고 512GB 단독 실제 부팅은 별도 물리 검증한다.

## 2026-11-05 512GB 부팅 가능 NAS OS 복제 정적 검증 완료

- 사용자 요청: “언제 알려주려고”라는 확인을 포함해, NAS에 연결한 512GB SSD의 부팅 복제 작업을 끝까지 감시하고 완료 시점과 다음 행동을 즉시 알려 달라고 했다.
- 대상 경계: 원본 OS는 Seagate FireCuda 520 2TB `/dev/nvme1n1` serial `7QH00LKA`, 사용자 데이터는 Crucial P3 2TB `/dev/nvme0n1p1` UUID `5d6f2c61-121b-4ce1-afdb-37d0daf49941`, 복제 대상은 JMicron USB by-id `usb-JMicron_Tech_DD56419883ACD-0:0`의 500,107,862,016바이트 `/dev/sda`다. 원본 두 SSD의 파티션과 파일시스템은 변경하지 않았다.
- 복제 결과: 대상에 EFI 512MiB FAT32 UUID `A2AC-AA0C`, root 약 463.3GiB ext4 UUID `528bad20-a641-4d29-9e51-cddaaf73eabe`, swap 2GiB UUID `ac4ca915-d45b-472d-973b-4989a1e47eb9`를 구성했다. 1차 rsync와 서비스 정지 후 최종 rsync를 완료하고 clone fstab에 새 root/EFI/swap과 기존 데이터 UUID를 기록했다.
- 부팅 구성: UEFI GRUB 일반 설치와 removable fallback 설치가 모두 성공했다. `EFI/BOOT/BOOTX64.EFI`는 960,080바이트이며 clone `grub.cfg`는 새 root UUID를 참조한다. 기존 잘못된 resume UUID는 새 swap UUID로 교체하고 커널 `6.1.0-31`, `6.1.0-28`, `6.1.0-27`의 initramfs와 GRUB를 다시 생성했다.
- 마운트 교정: 첫 후속 검사에서 host shared mount 전파 때문에 장기 서비스별 mount namespace가 복제 ext4를 계속 보유하는 것을 발견했다. namespace별 clone mount를 제거하고 마지막 보유자인 NetworkManager를 안전하게 재시작해 `/sys/fs/ext4/sda2`가 사라진 것을 확인했다. 후속 chroot 작업은 `unshare --mount --propagation private` 안에서 수행했다. 이후 복제/chroot 작업은 반드시 private mount namespace를 사용한다.
- 파일시스템 검증: 대상 ext4를 완전히 unmounted/released한 뒤 `e2fsck -f -y`로 카운트를 교정하고 `e2fsck -f -n`으로 다시 검사했다. 최종 두 검사 모두 2,774,766 files, 31,194,081 blocks로 일치했고 오류가 남지 않았다. FAT EFI도 `fsck.vfat -n`을 통과했다.
- 운영 서비스 복구: `ssh`, `tailscaled`, `nginx`, `docker`, `pm2-root`, `cloudflared`는 enabled+active, `msp-backend`는 online이다. `http://127.0.0.1:3030`과 `https://filemanager-nas.com`은 모두 HTTP 200이다. 정상 `/root/.pm2/dump.pm2`를 다시 저장했고 작업 중 잘못 생성된 빈 `/etc/.pm2`와 임시 helper 파일은 검증 후 제거했다.
- 기록: `NAS_PROJECT_LOG.xlsx`의 Request_Archive, Patch_Log, Do_Not_Break, Feature_Index, Relation_Map, Network_Config, 보류 작업, Generated_Check를 갱신했다. 수식 오류 0건, replacement/모지바케 의심 문자열 0건이며 변경 행 렌더를 확인했다.
- 남은 물리 검증: 소프트웨어 복제와 정적 검증은 완료했지만 512GB 단독 실제 UEFI 부팅은 아직 하지 않았다. 다음 단계는 NAS를 정상 종료한 뒤 원본 Seagate OS SSD만 분리하고 512GB 복제본과 Crucial 데이터 SSD로 부팅하는 것이다. 부팅 후 `/` UUID, `/mnt/nas`, 6개 서비스, PM2와 내부·외부 HTTP를 재검증한다. 성공 전 원본 OS SSD를 지우지 않으며 실패하면 원본 OS SSD를 다시 연결해 즉시 롤백한다.

## 2026-11-06 512GB 복제 OS 실제 부팅과 Crucial 데이터 SSD 검증 완료

- 사용자 요청: 첫 전원 켜기 뒤 사이트가 열린다고 알려 실제 부팅 상태를 검사하도록 했고, 잘못 뺀 SSD가 Crucial P3인지 확인한 뒤 물리 구성을 교정해 다시 켠 NAS를 최종 검사하도록 요청했다.
- 1차 시험 교정: 첫 시험에서는 GIGABYTE 512GB와 Seagate 원본 OS가 연결되고 Crucial P3가 빠져 있었다. 실제 kernel root와 EFI는 Seagate UUID였으며 `/mnt/nas`는 inactive였다. fstab의 데이터 항목이 `nofail`이라 사이트와 backend는 200으로 시작했지만, `/mnt/nas` 일반 디렉터리에 쓰기가 발생할 위험이 있어 파일 작업 중지를 즉시 안내했다. 사이트 접속 성공만으로 저장장치 구성을 정상 판정하지 않는다.
- 최종 물리 구성: Seagate FireCuda 원본 OS SSD를 분리하고 GIGABYTE GP-AG4500G 512GB serial `SN204908903096`와 Crucial CT2000P3PSSD8 2TB serial `2345E8844090`만 연결했다. Seagate는 현재 장치 목록에 없다.
- 실제 부팅 증거: `/proc/cmdline`의 root는 `528bad20-a641-4d29-9e51-cddaaf73eabe`, `/`는 GIGABYTE `/dev/nvme0n1p2`, `/boot/efi`는 `A2AC-AA0C`, swap은 `ac4ca915-d45b-472d-973b-4989a1e47eb9`다. `/mnt/nas`는 Crucial `/dev/nvme1n1p1` UUID `5d6f2c61-121b-4ce1-afdb-37d0daf49941`로 마운트됐다. root는 455G 중 111G, 데이터는 1.8T 중 90G 사용으로 확인됐다.
- 서비스 검증: `ssh`, `tailscaled`, `nginx`, `docker`, `pm2-root`, `cloudflared`는 enabled+active이고 failed unit은 0개다. `msp-backend`는 online, Docker OnlyOffice는 running이며 `/healthcheck`는 true다. `nginx -t` 성공, localhost 3030·NAS 공개 HTTPS·현재 Windows PC의 공개 HTTPS가 모두 HTTP 200이다. cloudflared는 root systemd 인스턴스 1개다.
- 파일시스템·디스크 상태: root와 데이터 ext4는 clean이다. 두 NVMe 모두 SMART overall-health PASSED, Critical Warning 0, Media and Data Integrity Errors 0이다. OS SSD 사용 수명 지표는 7%, 데이터 SSD는 0%다. Crucial의 NVMe error log count는 403이나 무결성 오류는 0이므로 장애로 단정하지 않고 이후 증가 여부를 관찰한다.
- 비차단 경고: BIOS에서 kvm_amd가 비활성화됐다는 부팅 로그와 기존 Tailscale DNS health 경고가 있다. NAS 서비스·DNS 조회·SSH·공개 사이트가 정상이라 이번 저장장치 작업에서는 BIOS나 DNS 설정을 변경하지 않았다.
- 기록·다음 조치: `NAS_PROJECT_LOG.xlsx`의 Request_Archive, Patch_Log, Feature_Index, Network_Config, Do_Not_Break, 보류 작업, Generated_Check를 실제 부팅 완료 상태로 갱신했다. 원본 Seagate OS SSD는 당분간 오프라인 롤백용으로 보존한다. 다음 계획된 재부팅 뒤 root/data UUID와 서비스 상태를 다시 표본 확인한다.

## 2026-11-06 분리한 Seagate 2TB의 노트북 복제 대상 재사용 판단

- 사용자 질문: NAS 원본 Seagate 2TB SSD를 포맷해야 노트북 내용을 복제할 수 있다고 지적했다.
- 결론: 분리한 Seagate를 노트북 전체 디스크의 복제 대상으로 재사용할 수 있다. 다만 전체 디스크 복제 도구는 대상의 기존 파티션과 파일시스템을 지우고 새 파티션 구조를 기록하므로 사전 포맷은 필요하지 않다. 파일만 복사하는 용도일 때만 NTFS 같은 파일시스템으로 별도 포맷한다.
- 안전 경계: 전체 복제를 시작하면 Seagate에 남은 NAS 원본 OS와 즉시 롤백할 수 있는 복구본이 사라진다. 복제 직전 Windows에서 모델 `Seagate FireCuda 520 SSD ZP2000GM30002`, serial `7QH00LKA`, 약 2TB를 다시 확인하고 노트북 내부 원본 SSD와 대상 Seagate의 방향을 바꾸지 않는다. NAS의 현재 GIGABYTE OS SSD와 Crucial 데이터 SSD는 작업 대상이 아니다.

## 2026-11-06 노트북 SSD 전체 복제 및 FireCuda 520 성능 확인

- 사용자 요청: 노트북 내부 WD 1TB Windows SSD를 분리한 NAS 원본 Seagate FireCuda 520 2TB에 부팅 가능하게 전체 복제하고, 교체 후 장기간 NAS 사용으로 성능이 저하됐는지 확인했다.
- 복제 전 식별: Windows 원본은 `WD PC SN560 SDDPNQE-1T00-1102` 약 953.9GiB, 대상은 USB JMicron bridge에 연결된 Seagate 약 1.82TiB였다. 58.9GiB Realtek 카드리더는 작업 대상에서 제외했다.
- 도구 교정: Hasleo Backup Suite Free는 시스템 디스크 복제가 유료였고, Hasleo Disk Clone Free도 Windows 시스템 디스크를 USB 대상으로 복제하는 기능을 막아 사용하지 않았다. 최종적으로 기존 `CLONEZILLA` 59GiB USB의 Clonezilla Live `3.3.3-37-amd64`를 사용해 오프라인 전체 디스크 복제를 진행했다.
- 실제 교체 결과: 노트북은 현재 `Seagate FireCuda 520 SSD ZP2000GM30002` 2TB NVMe에서 GPT system/boot로 정상 부팅한다. C:는 NTFS 약 1.82TiB 전체로 확장됐고 약 1.33TiB가 비어 있으며 Windows Storage 상태는 `Healthy/Online`이다.
- 성능 검증: Microsoft DiskSpd 2.3, 8GiB 임시 파일, cache-disabled/writethrough 조건에서 1MiB QD8 순차 쓰기 4008.71MiB/s, 순차 읽기 3176.92MiB/s를 기록했다. 4KiB QD32x4 70/30 혼합은 207,043 IOPS, 평균 지연 0.113ms였다. 측정 당시 전원 계획은 `Silent`였고 테스트 파일은 종료 후 삭제했다.
- 객관적 판단: Seagate 공식 2TB 사양은 최대 순차 읽기 5000MB/s, 쓰기 4400MB/s, 내구도 3600TBW다. 현재 쓰기는 정격에 근접하고 읽기는 Silent 전원 모드·직전 지속 쓰기 후 열 상태·시험 방식 차이를 고려하면 비정상 저하로 판단할 근거가 없다. NAS의 긴 가동 시간 자체보다 누적 쓰기량과 온도가 수명에 영향을 준다.
- 추가 상태: TRIM은 NTFS와 ReFS 모두 활성이다. 최근 30일 저장장치 이벤트 3건은 당시 제거된 `Harddisk3` USB 장치에 관한 것이며 현재 system disk인 `Disk 0` FireCuda 오류는 확인되지 않았다. 관리자 권한이 필요한 NVMe SMART `Percentage Used/Data Units Written`은 이번 일반 권한 검사에서 읽지 못했으므로 정확한 잔여 수명 백분율은 별도 관리자 SMART 검사로 확인한다.
- SMART 후속 실측: smartmontools 7.5로 NVMe SMART를 읽었다. overall-health `PASSED`, Critical Warning `0x00`, Available Spare 100%, Percentage Used 38%로 제조사 수명 지표상 약 62%가 남았다. 누적 읽기 658TB, 누적 쓰기 705TB, Power On Hours 23,762시간, Power Cycles 460회, Unsafe Shutdowns 186회다. Media and Data Integrity Errors는 0이며 Error Information 545건은 모두 `Invalid Field in Command`로 데이터 무결성 오류가 아니다. 성능 시험 직후 온도는 54~56°C였고 warning/critical temperature 누적 시간은 0이다. 짧은 NVMe self-test 시작은 Windows 일반 권한 IOCTL 접근 거부로 실행되지 않았으며 SMART 판정과 혼동하지 않는다.

## 2026-11-11 현재 NAS SSD 수명·마운트 안전 관리 운영 적용

- 사용자 요청과 전제: 사용자는 NAS SSD를 이미 교체했다고 정정했고, 현재 장치가 새 장치라는 전제에서 수명 관리 취약점을 보완하도록 요청했다. 이전 FireCuda 상태를 현재 NAS 상태로 섞지 않는다.
- 현재 운영 장치: OS는 GIGABYTE GP-AG4500G 500GB, 데이터는 Crucial CT2000P3PSSD8 2TB다. 실측 SMART는 두 장치 모두 PASSED, Critical Warning 0, Media and Data Integrity Errors 0이다. GIGABYTE는 Percentage Used 7%, 누적 쓰기 약 37.5TB, 32°C이고 Crucial은 Percentage Used 0%, 누적 쓰기 약 1.29TB, 31°C다.
- 가장 중요한 안전 보완: `/mnt/nas`가 단순 디렉터리로 존재하는지만 보지 않고 Linux `/proc/self/mountinfo`에서 실제 독립 마운트인지 확인한다. 데이터 SSD가 이탈하면 파일 경로·quota·filesystem 조회를 `NAS_STORAGE_UNAVAILABLE` 503으로 fail-closed하여 OS SSD의 빈 `/mnt/nas` 디렉터리에 업로드나 동기화 파일이 쓰이지 않게 했다.
- 관측과 제어: `smartctl -Aj` 결과를 serial 없이 요약하고 5분 캐시한다. 서버 설정 화면은 SSD별 건강 상태, 수명 사용률, 누적 쓰기, 온도, 여유 spare, 가동시간, 비정상 종료와 미디어 오류를 표시한다. 마운트 누락·SMART critical 전이와 복구는 MASTER 알림으로 남고, 위험 상태에서는 새 관리 작업을 차단한다.
- OS 쓰기 절감: root와 `/mnt/nas`에 `noatime`을 적용하고 `/etc/fstab`에 영구 반영했다. `vm.swappiness=10`, journald `SystemMaxUse=512M`, `RuntimeMaxUse=128M`, `MaxRetentionSec=30day`, 압축을 적용했다. 정전 손실을 키우는 `commit=60`, 로그 전체 비활성화, 관련 없는 Docker/OnlyOffice 재구성은 하지 않았다. 원래 fstab은 `/etc/codex-backups/fstab.pre-ssd-lifetime-20261111`에 보관했다.
- 유지 조건: `fstrim.timer`는 enabled+active 주간 실행을 유지한다. SMART의 Power On Hours나 Error Log Entries만으로 고장을 단정하지 않고 Percentage Used, Critical Warning, Media Errors, 온도와 증가 추세를 함께 본다.
- 마스터 UI 보완: 왼쪽 저장공간 영역의 MASTER 전용 동작을 `마스터 전용 · NAS 루트 (/)`와 `루트 경로 보기`로 명확히 표시했다. 기존 중앙 파일 작업공간 전환을 재사용하며 USER/MANAGER 권한, 개인 quota와 Windows NAS Drive 동기화 root는 확대하지 않았다.
- 검증: NAS backend 전체 193 tests 중 187 pass·0 fail·6 skip, SSD·mount·resource 집중 20 tests, frontend 정책 5 tests, UI contract 124, production/PDF.js build를 통과했다. 운영 bundle `main.f31d54b2.js` 배포, PM2 save, nginx 설정 검사, 필수 6개 서비스 enabled+active, `msp-backend` online, localhost/public HTTP 200을 확인했다. `/`와 `/mnt/nas`는 `rw,noatime`, journald 사용량은 적용 직후 약 48.8MiB였다.
- Git/기록: 기능 커밋 `3d9c08d`, 빌드 복구 `b019a75`, 제조사 접두어 모델 매칭 수정 `4cd5f2b`를 `cleanup/git-tracking-2026-06-08`에 push하고 NAS를 fast-forward했다. 정본 `docs/NAS_PROJECT_LOG.xlsx`의 Request_Archive, Patch_Log, Feature_Index, Relation_Map, Code_Map, Do_Not_Break, Generated_Check를 갱신했다.

## 2026-11-11 NAS 상시 I/O·네트워크 수명 최적화

- 사용자 요청: SSD 수명 관리의 후속으로 NAS·웹·Windows 연동에서 불필요하게 계속 데이터를 주고받거나 디스크에 기록하는 동작을 실제 측정하고 모두 안전하게 줄이도록 요청했다.
- 변경 전 실측: 30초 `/proc/<pid>/io` 표본에서 불필요한 GNOME Tracker가 `8,896,512B`, backend가 `897,024B`를 기록했다. Tracker는 손상된 SQLite 색인을 반복 복구했고, Windows Agent의 짧은 heartbeat·변경 조회는 `backend/data/linked_devices.json` 전체를 약 30초 단위로 계속 다시 썼다. resource history는 30초마다 JSONL을 추가하고 2분마다 사용자 저장공간 스캔을 수행했다.
- backend 합쳐 쓰기: `backend/deviceHeartbeatPersistence.js`를 추가해 장치 최신 상태는 메모리에 overlay하고 API·`device:status` 소켓에는 즉시 제공한다. 일반 heartbeat와 transient syncing/error는 최대 5분 단위로 durable flush하고, pause/revoke·관계 변화처럼 재시작 뒤에도 즉시 보존해야 하는 상태만 바로 저장한다. 매 agent 조회마다 `.msp-linked-device.json`을 다시 쓰던 동작도 제거했다.
- 자원 이력: 시스템 안전 판정은 기존 30초 표본을 유지한다. 디스크 history는 5분, 사용자 저장공간 snapshot은 4개 history마다 약 20분으로 줄였다. NAS mount/SMART 위험 전이는 history 주기를 기다리지 않고 즉시 알림·보존한다.
- Windows Agent `1.11.7`: 변경 또는 시작 직후 60초는 3초 조회를 유지하고 유휴 상태는 15초로 완화한다. heartbeat 15초, provider health 30초, 로컬 전체 감사 5분, 업데이트 확인 6시간을 사용한다. 원격에서 삭제된 로컬 항목을 Windows가 잠금 등으로 휴지통 이동하지 못하면 강제 삭제하지 않고 상태 파일에 남겨 5분 backoff로 재시도한다. 새 Agent와 설치 EXE를 다시 빌드하고 self-test를 통과시켰다.
- 웹 이벤트 우선: 파일 목록·알림·PC 장치 상태는 기존 Socket.IO 이벤트와 reconnect refresh를 즉시성의 기준으로 사용한다. 장애 복구용 polling만 파일·알림·PC 상태 5분으로 완화했다. 계정 localStorage는 `storage`/`nas:user-updated` 이벤트 우선, 30초 fallback이다. 실제 실행 중인 회의·문서 작업의 조건부 polling은 변경하지 않았다.
- OS 서비스: NAS에 필요 없는 `tracker-miner-fs-3.service`와 `tracker-extract-3.service`를 사용자 unit에서 mask하고 중지했다. Docker JSON 로그는 daily/10MiB/3회, root PM2 로그는 daily/5MiB/3회 `copytruncate` 회전 정책을 추가했다. `logrotate -d`와 timer enabled+active를 확인했다. 로그를 끄거나 OnlyOffice 컨테이너, nginx, Cloudflare/DNS를 재구성하지 않았다.
- 검증: backend 전체 205 tests는 197 pass·0 fail·8 환경성 skip이고 최종 heartbeat/device 집중 3개도 통과했다. UI contract 124 source, production/PDF.js build와 Agent self-test가 통과했다. 운영 NAS를 fast-forward하고 frontend를 백업 후 배포했으며 PM2 save, 필수 6서비스 active, localhost/public HTTP 200을 확인했다.
- 변경 후 실측: 30초 표본에서 상시 프로세스 `write_bytes`는 0이었고 `linked_devices.json`과 당일 resource history의 mtime·size가 변하지 않았다. Crucial 데이터 SSD는 20초 표본에서 쓰기 0이었다. GIGABYTE OS SSD는 커널·ext4 housekeeping을 포함해 20초 1,672 sectors(약 856KiB)를 기록했으므로 “완전 무쓰기”로 과장하지 않는다.
- 유지 경계: 실시간성을 되살린다는 이유로 짧은 polling과 전체 JSON 저장을 함께 복구하지 않는다. 이벤트가 즉시성, 긴 polling이 복구 안전망이다. 삭제 실패는 데이터 보호 때문에 강제 삭제하지 않는다. Tracker는 NAS 기능에 필요하지 않으므로 다시 활성화하지 않는다. 구형 Windows Agent는 배포된 `1.11.7` 자동 업데이트 경로를 사용한다.
- Git/기록: 코드·바이너리 커밋 `25e0060`, `5ed7cd3`, `52138dc`, `3c2d228`, `d237cc6`을 원격과 운영 NAS에 반영했다. 정본 `docs/NAS_PROJECT_LOG.xlsx`의 Request_Archive, Patch_Log, Do_Not_Break, Feature_Index, Relation_Map, Code_Map, Data_Files, Generated_Check를 갱신하고 수식 오류·의심 인코딩 0건과 변경 행 렌더를 확인했다.

## 2026-11-11 일반 파일 전송·고비용 동작 효율 개선

- 사용자 요청: 일반적인 파일 전송뿐 아니라 검색, 최근 파일, PC 동기화 목록, ZIP 다운로드, 관리 화면 조회 등 각종 동작에서 불필요한 CPU·메모리·SSD I/O·네트워크 사용을 전부 점검하고 안전하게 개선하도록 요청했다.
- 확인된 핵심 원인: quota 사전 검사가 실제 변경 전에 사용량 캐시를 지우고 완료 뒤 다시 지워 다중 업로드에서 사용자 루트 전체 순회가 반복될 수 있었다. 대용량 웹 청크는 multer incoming 파일에 한 번 쓴 뒤 `.uploading` 파일로 다시 복사해 payload 쓰기량이 약 2배였다. Agent 조각은 해시와 조립 때 각 조각 전체를 메모리로 읽었다. 폴더/공유 ZIP은 zlib level 9, PC manifest와 검색·최근 파일은 동일 revision에도 전체 트리를 다시 순회할 수 있었다. 서버 설정 패널은 SMART/디스크를 포함한 metrics를 5초마다 요청했다.
- 웹 대용량 업로드: 인증된 `POST /api/file/chunk/raw`를 추가했다. 브라우저는 `application/octet-stream`으로 조각을 보내고 backend는 소유권, upload ID, chunk index, 정확한 offset·Content-Length, 취소 상태, 동일 조각 동시 쓰기를 검증한 뒤 최종 임시파일의 해당 offset에 바로 스트리밍한다. 완료 marker는 임시 marker rename으로 원자적으로 남긴다. 구 `/api/file/chunk` multipart 경로는 이미 열린 구형 웹 bundle의 호환 fallback으로 유지한다.
- quota 경계: `assertQuotaAvailable` 안의 선행 cache invalidate를 제거했다. 성공한 웹/청크/Agent 업로드는 버전 보존을 고려해 incoming 전체 byte를 보수적으로 캐시된 디렉터리 사용량에 더한다. 이에 따라 같은 batch의 다음 파일은 전체 계정 루트를 다시 스캔하지 않는다. 삭제·이동·복구처럼 정확한 delta가 다른 작업은 기존 invalidate 경계를 유지한다.
- Agent 전송: 조각 SHA-256은 readFileSync 전체 버퍼 대신 read stream으로 계산하고, 조립도 각 part를 하나의 output stream에 순차 연결한다. 매 청크마다 바뀌지 않는 meta JSON을 다시 쓰던 동작도 제거했다. part 기반 resume 구조는 데이터 보호와 재시작 복구 때문에 유지한다.
- 목록/압축/관리 조회: Agent manifest는 fs.watch monitor revision별로 캐시하고 파일 이벤트 burst의 watcher-tree 재구축은 1초 coalescing한다. 웹 검색과 최근 파일도 mutation activity revision별 결과를 재사용한다. 폴더 및 공유 ZIP은 level 9에서 level 4로 낮춰 이미 압축된 Office·미디어의 불필요한 CPU 사용을 줄였다. 서버 설정 metrics fallback은 5초에서 30초로 완화했다.
- 검증 상태: 정적 문법과 diff 검사, backend 전체 205 tests(197 pass·0 fail·8 환경성 skip), frontend production/PDF.js build를 통과했다. 운영 NAS를 `474fe37`로 fast-forward하고 PM2 save, 필수 6서비스 active, msp-backend online, nginx 설정, localhost/public HTTP 200을 확인했다. Cloudflare 경유 실제 raw 70MiB/3청크 업로드는 최종 73,400,320바이트와 SHA-256이 원본과 일치했다. 임시 파일과 시험 로그인 세션을 제거하고 cmoe quota를 강제 재계산했으며 운영·로컬 worktree를 clean 상태로 복구했다. block 통계는 캐시/flush 시점 영향을 받으므로 단일 표본 수치를 쓰기 수명 절감률로 과장하지 않고, 구조상 제거된 incoming payload 복사 1회를 근거로 판단한다.
- 유지 경계: raw endpoint를 JSON/body parser가 먼저 소비하게 만들지 않는다. offset·길이 검증이나 multipart 호환 경로를 성급히 제거하지 않는다. cache는 반드시 파일 mutation revision 또는 성공한 업로드 delta와 결속하며 권한·quota 정확성을 성능보다 우선한다. ZIP은 저장 내용이 아니라 전송 압축 강도만 변경한다. Cloudflare/DNS/nginx/OnlyOffice/HWP 설정은 이번 작업에서 변경하지 않는다.

## 2026-11-12 NAS 전체 성능·기능 무손실 효율 구조 감사

- 사용자 요청: 기존 전송·상시 I/O 최적화 외의 부분도 현재 구조가 최선인지, 기능과 성능을 해치지 않으면서 효율을 더 높일 방법이 있는지 연구한다. 이번 단계는 연구와 기록만 수행했고 소스·운영 설정·서비스는 변경하지 않았다.
- 현재 규모와 상태: 운영 저장소와 로컬은 `acdc915` clean이다. `/mnt/nas/users`는 파일 4,166개·디렉터리 781개이며 backend는 표본 시 CPU 약 0.5%, RSS 약 95MiB, FD 20개였다. backend JSON은 최대 약 155KiB이고 notifications 250건, share logs 349건, conversations 16건, messages 9건이다. 필수 6서비스는 active이고 localhost HTTP 200은 약 4ms, 공개 HTTP 200은 약 372ms였다. 현재는 DB·cluster가 필요한 부하가 아니다.
- 이벤트 루프 위험: 전체 4,166파일과 780디렉터리를 sync stat하는 hot-cache 표본은 약 90ms, 최대 950-entry 디렉터리 list+stat은 약 8.9ms였다. 현재는 감당 가능하지만 `storageQuota`, 검색, 최근 파일, manifest처럼 크기가 제한되지 않은 재귀 sync 순회는 데이터가 10~100배 커지면 Node 요청 전체를 멈출 수 있다. 모든 sync 호출을 무차별 교체하지 않고 unbounded 경로만 bounded async worker 또는 증분 metadata index로 옮기는 것이 안전하다.
- 프런트 낭비: production main JS는 약 2.28MiB raw이며 `FileViewer`가 Monaco, PDF, Markdown, OnlyOffice, HWP 계열을 정적 import한다. `PersistentMainRoutes`는 NAS를 플랫폼·설정 화면에서도 계속 mount해 숨겨진 상태에서도 favorites와 파일 목록을 읽고 Socket.IO listener와 5분 fallback 동기화를 유지한다. 권장안은 NAS를 최초 진입할 때만 lazy mount하고 이후 WindowContext·열린 창 상태는 유지하되 숨김 상태의 네트워크 작업만 멈추는 것이다. viewer는 실제 파일 형식별로 lazy load하고 NAS 아이콘 hover/click에 prefetch한다.
- Socket.IO 중복: `frontend/src/socket.js`의 공용 연결과 `App.js`가 로그인 후 새로 만드는 appSocket이 동일 origin에 동시에 연결된다. 공용 연결은 파일·장치·설정·회의에, appSocket은 강제 로그아웃·채팅·알림에 쓰인다. 하나의 SocketProvider로 합칠 수 있지만 로그인 전 guest meeting, 로그인 후 auth cookie, duplicate/forced logout, chat, notifications, files, device events를 모두 회귀 검증해야 한다. `frontend/src/components/socket.js`는 localhost 전용 미사용 잔재로 확인됐다.
- 정적 자산: 해시가 붙은 JS/CSS도 현재 `max-age=14400, must-revalidate` 및 Cloudflare `REVALIDATED`로 제공되고 Node/Express를 경유한다. `index.html`은 계속 no-store로 두고 해시 정적 자산만 `public,max-age=31536000,immutable`로 바꾸는 것이 저위험 고효율이다. Nginx 직접 정적 제공은 두 번째 단계로 검토하되 `/api`, `/socket.io`, SPA fallback과 OnlyOffice `/cache`·`/web-apps` 경계를 건드리지 않는다.
- 메타데이터 저장: chat, notifications, shares/share logs는 변경마다 JSON 전체를 parse/write하지만 현재 파일 크기와 건수가 작아 즉시 SQLite로 옮길 이득보다 migration 위험이 크다. JSON 5~10MiB, 행 10,000개, p95 write 50ms 초과 또는 동시 사용자 증가를 관측하면 고성장 메타데이터만 SQLite WAL로 옮긴다. 사용자 파일 payload는 계속 filesystem에 둔다.
- Agent 대용량 전송: 현재 Agent part resume 구조는 스트림화됐지만 part 작성 뒤 최종 파일 조립으로 payload 쓰기가 한 번 더 남는다. 단일 preallocated temp 파일에 random-access chunk를 쓰는 방식은 수명상 이득이 있으나 range lock, per-chunk marker/hash, power-loss resume, protocol version, 구형 Agent 호환이 필요하므로 Windows 격리 VM의 중단·재부팅·재전송 E2E 뒤에만 판단한다.
- 하지 않을 것: 현재 0.5% CPU에서 PM2 cluster, Redis, Elasticsearch, object storage를 도입하지 않는다. cluster는 Socket.IO sticky session·공유 adapter와 watcher 단일화가 선행되지 않으면 이벤트 중복과 상태 분리를 만든다. 짧은 polling을 되살리거나 streaming 업로드/다운로드를 전체 메모리 버퍼로 바꾸지 않는다. 열린 NAS 창을 단순 unmount해 상태를 잃지 않는다.
- 권장 구현 순서: A) NAS lazy first-mount·숨김 네트워크 pause, viewer type별 code split, hashed static immutable cache를 한 독립 단계에서 전후 bundle·request 수·창 상태로 검증한다. B) Socket.IO 단일화를 별도 단계에서 guest meeting·auth/chat/files/device 이벤트 E2E로 검증한다. C) 파일 수와 event-loop 지연을 계측한 뒤 unbounded scan worker/metadata index를 도입한다. D) 성장 임계치에서만 SQLite WAL을 적용한다. E) Agent 단일 임시파일은 Windows 장애 E2E 뒤 결정한다.
- 기록: 정본 `docs/NAS_PROJECT_LOG.xlsx`의 Request_Archive, Patch_Log, Do_Not_Break, 보류 작업, Generated_Check를 갱신했다. 추가 행 재수입 검증, 수식 오류 0건, 보류 작업 렌더를 확인했다.

## 2026-11-12 프런트 지연 로딩·단일 소켓·정적 캐시 운영 적용

- 사용자 승인: 앞선 구조 감사의 저위험 1차 권장안을 실제 구현·검증·운영 배포하고, 변경점과 전후 효율 및 남은 과제를 정본 메모리에 상세히 기록하도록 요청했다.
- 초기 로드 분리: `frontend/src/App.js`의 플랫폼·설정·NAS·로그인·가입·회의 초대·공유 링크 라우트와 GlobalAppWindowLayer/AI 패널을 lazy chunk로 바꿨다. NAS는 첫 `/nas` 진입 또는 NAS 파일/폴더 창 호출 때만 mount하고, 한 번 연 뒤에는 경로·선택·창 상태를 잃지 않도록 유지한다.
- 숨김 작업 정지: `showWorkspace=false` 동안 favorites·검색·파일 목록·저장공간 조회, 키/마우스 선택 listener, Socket.IO 파일 변경 listener, 5분 fallback polling과 폴더 창 조회를 정지한다. 다시 보일 때 목록·favorites·저장공간을 즉시 갱신한다. 전송 컨텍스트와 진행 중 업로드를 의도적으로 취소하지 않는다.
- 파일 형식별 viewer: Monaco, Markdown, PDF, OnlyOffice, HWP와 Document/Note/Meeting Studio를 실제 파일·앱을 열 때만 로드하도록 분리했다. NAS 파일 viewer와 공유 링크 미리보기 양쪽에 동일 원칙을 적용했다.
- Socket.IO 통합: 로그인 후 `App.js`가 별도 생성하던 연결을 제거하고 `frontend/src/socket.js` 하나를 인증·채팅·알림·파일·장치·회의 이벤트가 공유한다. 게스트와 로그인 계정 정체성이 바뀔 때만 reconnect해 cookie/auth handshake를 갱신한다. 미사용 localhost 전용 `frontend/src/components/socket.js`는 제거했다.
- 정적 캐시: 콘텐츠 해시가 붙은 `/static/js`, `/static/css`, `/static/media`만 `public, max-age=31536000, immutable`로 제공한다. `index.html`은 `no-store`, 해시 없는 JS/CSS는 revalidate를 유지한다. `backend/staticAssetPolicy.js`와 테스트를 추가해 SPA/업데이트 경계를 고정했다.
- 전후 수치: main raw는 2,277,271B에서 1,003,376B로 1,273,895B(-55.94%) 줄었고, 로컬 gzip은 641,296B에서 295,758B로 345,538B(-53.88%) 줄었다. 운영 Linux build의 main gzip은 284.44KiB다. 로그인 세션의 Socket.IO 생성점은 2개에서 1개가 됐고, 플랫폼/설정처럼 NAS가 숨은 동안 NAS 주기·이벤트 기반 조회는 0이다. NAS 재표시 시 즉시 갱신하므로 최신성은 유지한다.
- 회귀 가드: `frontend/scripts/verify-performance-contract.mjs`가 NAS lazy mount, 숨김 작업 pause, Socket.IO 단일 생성점, heavy viewer eager import 금지를 검사한다. `backend/tests/staticAssetPolicy.test.js`는 해시/비해시/HTML 캐시 경계를 검사한다.
- 검증: NAS Linux backend 전체 198 tests는 192 pass·0 fail·6 환경성 skip이다. frontend production/PDF.js build, UI contract, performance contract를 통과했다. 로컬 Windows frontend Jest 전체는 Node 26 환경의 선택적 `canvas` native binary 누락으로 완주하지 못했으나 실행된 실제 테스트는 통과했고, 배포 기준은 NAS Linux 검증으로 삼았다.
- 운영 배포: 코드 commit `bfd746a`를 `cleanup/git-tracking-2026-06-08`에 push하고 NAS를 fast-forward했다. 기존 정적 배포본은 `/home/limchanyoung/deploy-backups/frontend-pre-bfd746a-20261112T1015`에 보관했다. build와 `/var/www/html` main SHA-256 일치, 해시 main의 1년 immutable header, nginx 설정, 필수 6서비스 enabled+active, `msp-backend` online, PM2 save, OnlyOffice health true, localhost/public HTTP 200을 확인했다.
- 실브라우저: 운영 계정으로 로그인해 `/platform` 표시, 파일 관리자 진입, `/nas` 목록·quota·빠른 접근 표시와 재진입을 확인했다. 해당 흐름의 browser console warning/error는 0이었다.
- 유지 경계: NAS를 매번 unmount해 상태를 잃지 않는다. 숨김 pause가 업로드를 취소하지 않게 한다. Socket.IO 생성점을 다시 늘리거나 guest meeting·로그인/로그아웃 auth 재협상을 깨지 않는다. 1년 immutable은 해시 정적 자산에만 적용한다. Cloudflare/DNS/nginx routing/OnlyOffice/HWP proxy는 변경하지 않았다.
- 남은 규모 임계형 과제: 파일 수·JSON 크기·p95 event-loop/API 지연을 관측하다 임계 초과 시 unbounded recursive scan만 bounded worker/증분 index로 옮긴다. JSON이 약 5~10MiB 또는 10,000행, p95 write 50ms를 넘는 성장 구간에서 채팅·알림·공유 메타데이터를 SQLite WAL로 검토한다. Windows Agent 단일 preallocated temp 파일 방식은 격리 VM에서 강제 종료·재부팅·부분쓰기 resume E2E를 먼저 통과해야 한다.
- 메모리 기록: `docs/NAS_PROJECT_LOG.xlsx`의 Request_Archive, Patch_Log, Do_Not_Break, Feature_Index, Relation_Map, Code_Map, Generated_Check, 보류 작업을 갱신했다. 변경 행 재수입·렌더와 수식 오류 0건을 확인했다.

## 2026-11-12 NAS 내부 ZIP 압축 해제 운영 적용

- 사용자 요청: NAS 파일 관리자 안에서 ZIP을 풀고, `새 폴더를 만들어 풀기`와 `내부 항목을 선택 위치에 바로 풀기`를 선택하게 한다. 새 폴더 이름을 입력할 수 있고 대상 폴더도 선택하며 기본 대상은 ZIP 파일이 있는 경로다.
- 사용자 흐름: ZIP 파일 우클릭 메뉴에 `압축 풀기…`를 추가했다. 기본값은 `새 폴더를 만들어 그 안에 풀기 (권장)`이며 폴더 이름은 ZIP 확장자를 뺀 파일명이다. `선택한 위치에 내부 파일·폴더를 바로 풀기`도 제공한다. 재사용 가능한 `NasItemPickerDialog`로 다른 NAS 폴더를 고를 수 있고, 동일 이름 충돌은 목록과 함께 안내한다.
- API: 인증된 `POST /api/file/extract-zip`을 추가했다. body는 `sourcePath`, `destinationPath`(생략 시 ZIP 부모), `mode: folder|here`, folder 모드의 `folderName`이다. 결과는 실제 대상 경로, 항목/파일/폴더 수와 해제 byte를 반환한다. 기존 항목이 있으면 `409 EXTRACT_DESTINATION_EXISTS`로 중단하며 자동 덮어쓰거나 부분 병합하지 않는다.
- 스트리밍: 기존 문서 생성용 JSZip을 압축 해제에 재사용해 전체 ZIP을 메모리에 올리지 않았다. `yauzl@3.2.0` lazy entry로 중앙 directory를 먼저 검사하고 각 파일을 stream pipeline으로 해제한다. 임시 데이터는 사용자 동기화 경로가 아니라 `/mnt/nas/.agent_incoming/web/zip-extract-*`에 두고 완료 뒤 같은 filesystem rename으로 최종 위치에 반영한다.
- 보안 경계: `../`, 절대 경로, Windows drive 경로, NUL, 중복 경로와 심볼릭 링크를 거절한다. 암호 ZIP은 명시적으로 미지원 응답을 준다. 최대 50,000항목, 총 해제 250GiB, 100MiB 이상 항목/전체의 1,000배 초과 압축률을 차단하고 실제 stream byte가 중앙 directory 예상치를 넘으면 중단한다. 사용자 계정 access base와 realpath 경계, 예상 총량 quota 검사를 모두 통과해야 한다.
- 실패 안전: 해제 중 오류는 staging을 제거한다. 직접 풀기에서 승격 도중 문제가 생기면 이번 작업이 새로 옮긴 항목만 되돌린다. 완료된 실제 파일을 활동 기록 실패 때문에 삭제하지 않으며 quota cache 갱신 실패 시 정확 재계산 경계로 전환한다. 성공은 `archive-extracted` 활동과 기존 `files:changed` 이벤트를 남겨 웹·PC 동기화가 완료된 결과만 보게 한다.
- 자동 검증: 로컬 backend 전체 202 tests는 194 pass·0 fail·8 환경성 skip, NAS Linux는 196 pass·0 fail·6 환경성 skip이다. frontend production/PDF.js build, UI contract 132 source, performance contract가 통과했다. ZIP 경로 정규화·traversal 차단·Unix symlink 감지·한글 파일 stream 추출 테스트와 UI 계약 검사를 추가했다.
- 실제 API E2E: 공개 사이트에 합성 한글 ZIP을 업로드해 `새 폴더 결과`와 `직접 풀기` 두 방식으로 각각 파일 2개·폴더 1개·34B를 풀었다. 다운로드한 한글 파일 byte가 원본과 일치했다. 같은 위치에 직접 풀기를 반복하면 409와 충돌 코드가 반환됐고 기존 파일은 보존됐다. 시험 폴더를 휴지통 이동 후 영구 삭제해 quota cache를 정상 무효화했고 ZIP staging 잔여 0을 확인했다.
- 실브라우저: 운영 Chrome NAS 탭에서 실제 ZIP 우클릭 메뉴, 방식 radio, 기본 폴더 이름, ZIP이 있는 `/진단리포트 참고` 기본 위치, 위치 선택기와 현재 위치 선택, 무덮어쓰기 설명, 취소 동작을 확인했다. 해당 흐름의 console warning/error는 0이었고 실제 사용자 ZIP은 풀지 않았다.
- 운영 배포: 기능 commit `e84f955`를 원격과 NAS에 반영했다. backend dependency를 `npm ci --omit=dev`로 설치하고 PM2를 재시작·저장했다. 정적 파일은 `/home/limchanyoung/deploy-backups/frontend-pre-e84f955-20261112T133509`에 백업 후 `main.572a734e.js`를 배포했다. 필수 6서비스 active, `msp-backend` online, localhost/public HTTP 200과 build/live main 일치를 확인했다.
- 유지 경계: 기존 항목 자동 덮어쓰기를 추가하지 않는다. 압축 해제 staging을 개인 NAS/PC 동기화 경로로 옮기지 않는다. quota·경로·symlink·압축률 방어를 UI 편의를 이유로 완화하지 않는다. 현재 지원 형식은 ZIP이며 암호 ZIP, RAR, 7z를 지원한다고 표시하지 않는다. Cloudflare/DNS/nginx/OnlyOffice/HWP 설정은 변경하지 않았다.
- 메모리 기록: 정본 `docs/NAS_PROJECT_LOG.xlsx`의 Request_Archive, Patch_Log, Do_Not_Break, Feature_Index, Relation_Map, Code_Map, API_Routes, Generated_Check를 갱신했다. 변경 행 재수입·렌더와 수식 오류 0건을 확인했다.

## 2026-11-12 로그인 장부 정합성과 유휴 SSD 쓰기 보완

- 사용자 문제: 장시간 동작이 없을 때 로그인 유지가 SSD 읽기·쓰기를 계속 발생시키는지 확인하고, 화면에서는 로그아웃됐는데 다음 로그인 때 기존 로그인 충돌이 뜨는 서버 장부 불일치를 해결하도록 요청했다.
- 실제 원인: `cmoe`의 `activeSessions`에 5개가 남아 있었고, 그중 4개는 같은 날 ZIP 공개 API E2E에서 생성한 Codex 시험 세션이었다. 시험 로그인 뒤 `/api/logout`을 호출하지 않아 서버 장부에 남은 것이며 사용자 UI만의 착시가 아니었다. 현재 실제 브라우저 세션 1개는 보존하고 발급 시각이 정확히 일치한 시험 세션 4개만 백업 후 제거했다.
- 로그아웃 경계: `/api/logout`은 이제 JWT의 서명은 반드시 검증하되 로그아웃 용도에 한해 만료 시각을 무시한다. 따라서 만료된 브라우저 토큰도 해당 `sessionId`의 서버 장부를 정리할 수 있고, 다른 secret으로 서명됐거나 변조된 토큰은 신뢰하지 않는다. 명시적 상단 로그아웃뿐 아니라 legacy Header도 서버 logout을 먼저 호출한다.
- 자동 로그아웃 경계: 일반 API의 401로 프런트가 로그인 화면으로 이동할 때 로컬 상태만 지우지 않고 `fetch('/api/logout', { credentials: 'include', keepalive: true })`로 서버 세션 해지를 요청한다. 페이지 이동 중에도 요청이 살아 있도록 keepalive를 사용한다.
- 만료 장부 정리: backend 시작 시 모든 계정의 만료 `activeSessions`를 정리하고, 이후 1시간마다 메모리에서 검사한다. 실제로 제거할 만료 세션이 있을 때만 `members.json`을 저장하므로 매시간 불필요한 SSD 쓰기는 만들지 않는다. 첫 운영 재시작에서 기존 만료 세션 13개를 추가 정리했다.
- 유휴 I/O 결론: 사용자 입력이 없다는 이유만으로 세션 장부를 주기적으로 다시 저장하지 않는다. Socket.IO ping은 네트워크·메모리 활동이고 로그인, 인증 소켓 연결, 명시적 로그아웃, 비영구 세션 disconnect 확정, 실제 만료 세션 제거 같은 상태 변화 때만 약 27~32KiB의 `members.json` 전체 저장이 발생한다. 20초 유휴 실측에서 파일 mtime `2026-11-12 17:04:20.345097847 +0900`, size 27,255B, blocks 56이 전후 동일했다. `noatime` 마운트이므로 읽기 자체가 access-time 쓰기를 만들지 않는다.
- 로그인 유지 정책: `loginPersistenceEnabled=false` 계정은 브라우저 session cookie와 1일 JWT를 사용하고, 인증 소켓이 끊긴 뒤 60초가 지나면 서버 세션을 정리한다. 단순히 화면을 보고 있지 않는 것만으로 로그아웃하지 않으며, 네트워크·브라우저 종료로 연결이 끊기면 비영구 정책에 따라 정리된다. 장기 유지가 필요한 사용자는 별도의 로그인 유지 설정을 사용해야 한다.
- 검증: 로컬 backend 208 tests는 199 pass·0 fail·9 skip, NAS Linux는 202 pass·0 fail·6 skip이다. 만료됐지만 정상 서명된 logout token 허용과 잘못된 secret 거부 테스트를 추가했다. UI contract 132 source와 production/PDF.js build를 통과했다. 운영 `cmoe` 세션은 정리 후 정확히 1개이며, 필수 6서비스 enabled+active, `msp-backend` online, PM2 save, localhost/public HTTP 200과 무토큰 logout 성공을 확인했다.
- 배포·복구: 코드 commit `53236f3`을 `cleanup/git-tracking-2026-06-08`에 push하고 운영 NAS를 fast-forward했다. 배포 전 정적 파일과 `members.json`은 `/home/limchanyoung/deploy-backups/20261112-auth-session-53236f3`에 백업했다. Cloudflare/DNS/nginx/OnlyOffice/HWP 설정은 변경하지 않았다.
- 유지 경계: 프런트 상태만 지우는 logout 경로를 다시 만들지 않는다. logout에서 JWT 서명 검증을 생략하지 않는다. 유휴 heartbeat마다 `members.json`을 쓰지 않는다. E2E 로그인은 성공·실패와 무관하게 `finally`에서 `/api/logout`을 호출해 시험 세션을 남기지 않는다.

## 2026-11-12 NAS 일반 폴더의 서버 내부 ZIP 생성 운영 적용

- 사용자 요청: 일반 폴더도 NAS 파일 관리자 안에서 ZIP 파일로 만들 수 있게 한다. 기존 `폴더 다운로드`와 달리 결과 ZIP을 사용자의 NAS 저장공간에 영구 파일로 남긴다.
- 사용자 흐름: 일반 폴더 우클릭 메뉴에 `ZIP 파일로 압축…`을 추가했다. 기본 ZIP 이름은 `폴더명.zip`, 기본 저장 위치는 원본 폴더의 부모다. 사용자는 이름을 바꾸고 기존 `NasItemPickerDialog`로 다른 NAS 폴더를 선택할 수 있다. `.zip`을 생략하면 서버가 붙이며 원본 보존과 무덮어쓰기 원칙을 다이얼로그에 명시한다. linked-device 특수 항목은 일반 폴더와 구분해 이 메뉴를 노출하지 않는다.
- API: 인증된 `POST /api/file/create-zip`을 추가했다. body는 `sourcePath`, `destinationPath`(생략 시 원본 부모), `fileName`이다. 성공 응답은 source/destination, 최종 파일명, 항목·파일·폴더 수, 원본 byte와 ZIP byte를 반환한다. 같은 이름이 있으면 `409 ZIP_DESTINATION_EXISTS`로 중단하고 덮어쓰지 않는다.
- 스트리밍·형식: `backend/zipCreationService.js`가 디렉터리를 순회하고 archiver zlib level 4로 파일을 stream 압축한다. ZIP 내부 root는 원본 폴더 자체가 아니라 그 내용이다. 따라서 기본 `폴더명.zip`을 기존 ZIP 해제의 기본 `폴더명` 새 폴더에 풀어도 `폴더명/폴더명/...` 이중 중첩이 생기지 않는다. 한글 경로와 빈 폴더를 보존하며 완전히 빈 폴더도 empty ZIP으로 생성·해제할 수 있게 했다.
- 보안·계정 경계: source와 destination은 `getValidatedPath`와 `assertRealPathInside`로 현재 계정 access base에 고정한다. 심볼릭 링크는 따라가지 않고 전체 작업을 거절해 계정 밖 데이터 유출을 막는다. 일반 파일·폴더가 아닌 항목과 50,000개 초과 항목도 거절한다. 원본 폴더는 읽기만 하며 이동·수정·삭제하지 않는다.
- quota·동기화 경계: 완성 전 ZIP은 개인 NAS/PC 동기화 경로가 아닌 `/mnt/nas/.agent_incoming/web/zip-create-*`에 둔다. 실제 생성된 ZIP 크기로 quota를 확인한 뒤 `linkSync`의 원자적 `EEXIST` 경계로 최종 이름을 만들고 staging link를 제거한다. 이 방식은 마지막 순간의 동일 이름 경쟁에서도 기존 파일을 덮어쓰지 않으며 PC 동기화는 완성된 ZIP만 본다. 실패하면 staging만 정리한다.
- 활동·실시간 반영: 성공 시 `archive-created` mutation 활동을 기록하고 기존 `files:changed` 경로를 통해 웹과 PC 동기화 갱신을 유도한다. quota cache에는 실제 ZIP byte만 성공 뒤 더하고 cache 갱신 실패 시 정확 재계산으로 전환한다.
- 자동 검증: 로컬 backend 전체 206 tests는 197 pass·0 fail·9 환경성 skip, NAS Linux는 200 pass·0 fail·6 환경성 skip이다. 한글 파일/중첩/빈 폴더 생성→검사→해제 왕복, empty ZIP, symlink 거부 테스트를 추가했다. 로컬·NAS production/PDF.js build와 UI contract 132 source가 통과했다.
- 실제 API E2E: 공개 사이트에서 합성 한글 폴더와 하위 폴더를 만들고 ZIP 생성→기존 해제 API로 다시 풀어 이름 보존을 확인했다. `.zip` 자동 부착, 동일 이름 재생성 409, 영문·한글 경로 왕복을 검증했다. 모든 시험 폴더는 휴지통 이동 후 영구 삭제했다.
- 실브라우저: 운영 Chrome NAS 탭에서 실제 일반 폴더 `pcc`를 우클릭해 `ZIP 파일로 압축…` 메뉴를 확인했다. 설정창의 원본 `pcc`, 기본 이름 `pcc.zip`, 기본 위치 `/`, 위치 선택 버튼, 원본 보존·무덮어쓰기 안내와 취소 동작을 확인했다. 실제 사용자 폴더는 압축하지 않았다.
- 운영 배포: 기능 commit `5e4ac1f`를 원격과 NAS에 반영했다. 서버 전체 테스트와 frontend build 뒤 기존 정적 배포본을 `/home/limchanyoung/deploy-backups/frontend-pre-5e4ac1f-*`에 백업하고 `/var/www/html`을 교체했다. PM2 재시작·save, 필수 6서비스 enabled+active, `msp-backend` online, localhost/public HTTP 200을 확인했다. Cloudflare/DNS/nginx/OnlyOffice/HWP 설정은 변경하지 않았다.
- 유지 경계: 미완성 ZIP을 개인 동기화 경로에 만들지 않는다. 최종 파일 생성은 기존 항목을 원자적으로 덮어쓰지 않는 경계를 유지한다. symlink 방어, 계정 경로 확인, 실제 ZIP 크기 quota 검사와 실패 staging 정리를 제거하지 않는다. 원본 폴더 내용 root 형식을 이중 폴더가 생기는 형식으로 바꾸지 않는다.
- 메모리 기록: 정본 `docs/NAS_PROJECT_LOG.xlsx`의 Request_Archive, Patch_Log, Do_Not_Break, Feature_Index, Relation_Map, Code_Map, API_Routes, Generated_Check를 갱신했다. 변경 행 재수입·렌더와 수식 오류 0건을 확인했다.

## 2026-11-12 회원가입을 단순 관리자 승인 방식으로 복원

- 사용자 요청: 공개 회원가입을 이전처럼 `아이디`, `비밀번호`, `비밀번호 확인`만 입력하고 관리자에게 승인 요청이 가는 구조로 되돌린다. 요청 즉시 계정을 만들거나 로그인시키지 않는다.
- 사용자 화면: `/signup`은 세 입력칸, `관리자에게 가입 요청` 버튼, `가입 요청은 관리자 승인 후 사용할 수 있습니다.` 안내와 로그인 링크만 표시한다. 일반 공개 요청에서는 계정 유형·이메일·조직·초대 코드·닉네임을 입력받지 않는다.
- 서버 처리: 일반 요청의 nickname/displayName은 ID에서 파생하고 account type은 `UNCLASSIFIED`로 둔다. 기존과 같이 비밀번호 최소 10자와 확인 일치, bcrypt hash, ID 및 `id@cresero.com` 예약 충돌, pending 요청당 기본 20GB quota와 전체 저장공간 507 경계를 검사한 뒤 `requests.json`에 pending request만 저장한다. 관리자의 기존 승인/거절 흐름이 실제 계정·저장공간 생성 경계이며 승인 전에는 로그인할 수 없다.
- 기존 초대 링크 호환: 관리자가 이미 발급한 `?invite=` 링크는 깨지지 않는다. 프런트는 토큰을 메모리에 읽고 주소창 query를 즉시 지운 뒤 숨은 값으로 요청에만 보낸다. 서버의 `validateSignupInvitation`이 토큰을 검증·소비하고 초대 유형과 메일을 파생한다. 공개 화면에는 조직 필드가 다시 나타나지 않는다.
- 백업과 복구점: 확장형 회원가입 화면은 별도 중복 파일을 만들지 않고 Git commit `d8fd8fa`에 그대로 보존했다. 이번 기능 commit은 `13d406a`다. 배포 전 정적 파일은 `/home/limchanyoung/deploy-backups/20261112-simple-signup-13d406a/frontend`에 백업했다.
- 자동 검증: NAS backend 전체 210 tests는 204 pass·0 fail·6 환경성 skip이다. 공개 일반 요청과 초대 메타데이터 보존 회귀검사를 추가했다. frontend UI contract 132 source와 production/PDF.js build를 통과했다.
- 운영 검증: Chrome에서 실제 `/signup`의 입력칸이 정확히 세 개이고 관리자 승인 안내·버튼이 보이는 것을 확인했다. 데이터를 남기지 않는 공개 API 실패 경계로 누락·짧은 비밀번호·불일치 400과 사용 중 ID 409를 확인했다. 내부·공개 HTTP 200, 필수 6서비스 enabled+active, `msp-backend` online, PM2 save를 확인했다.
- 유지 경계: 공개 UI를 다시 복잡한 조직 양식으로 만들지 않는다. 단순화를 이유로 해시 저장, 비밀번호 확인, ID/메일 예약, pending quota, 관리자 승인 전 로그인 차단을 제거하지 않는다. 초대 메타데이터는 사용자가 입력한 공개 필드가 아니라 검증된 invite 토큰에서만 파생한다. Cloudflare/DNS/nginx/OnlyOffice/HWP 설정은 변경하지 않았다.
- 메모리 기록: 정본 `docs/NAS_PROJECT_LOG.xlsx`의 Request_Archive, Patch_Log, Do_Not_Break, Feature_Index, Relation_Map, Code_Map, API_Routes, Generated_Check를 갱신했다. 변경 행 재수입·렌더와 수식 오류 0건을 확인했다. 기존 `??` 검색 8건은 모두 인코딩 파손 사례를 설명하는 과거 기록과 실제 사용자 문장으로, 이번에 새로 생긴 깨짐은 없다.


## 2026-11-28 hy-pc SSH public key registration

- User authorized registration of the supplied hy-pc ED25519 public key for limchanyoung. No private key or password was used.
- Verified existing trusted SSH from chan to 100.80.39.112: user limchanyoung, host chanyoung; Tailnet shows NAS as nas-server and peer hy at 100.112.58.112 (peer/key ownership not independently confirmed).
- Registration: {"result": "added", "matches": 1, "before_lines": 4, "after_lines": 5, "fingerprint": ["256 SHA256:iPr2AaHYw2X9TjoMot5/WHauFftnwVTveqrqcF9kSXs hy-pc (ED25519)"], "backup": "/home/limchanyoung/.ssh/authorized_keys.before-hy-pc-20261128T064808Z", "ssh_dir_mode": "0o700", "authorized_keys_mode": "0o600"}
- Existing entries preserved; SSH directory 700 and authorized_keys 600. No password authentication or Tailscale policy changes.
- Remaining verification: hy-pc must execute ssh with its own id_nas private key; server registration alone does not verify client signing. Workbook update pending.

- Record completion: updated Request_Archive, Patch_Log, Network_Config, Generated_Check and pending client verification row in docs/NAS_PROJECT_LOG.xlsx. Artifact-tool export was reopened: all original cell values preserved, five appended rows verified, changed rows visually reviewed. NAS workbook source hash checked before atomic replacement.
- Final verification: target key fingerprint SHA256:iPr2AaHYw2X9TjoMot5/WHauFftnwVTveqrqcF9kSXs; client signing test remains pending.

## 2026-11-28 Hayeon separate Linux administrator account

- User requested a separate account with all access, including full server administration. Authorized account name: hayeon; supplied hy-pc public key; SSH-key-only login and passwordless sudo. Client login verification remains pending.
- Created hayeon with home /home/hayeon, shell /bin/bash, sudo group. Password was not set or shared.
- Registered exactly one hy-pc ED25519 key for hayeon; fingerprint SHA256:iPr2AaHYw2X9TjoMot5/WHauFftnwVTveqrqcF9kSXs. Home 750, .ssh 700, authorized_keys 600, ownership hayeon. Existing limchanyoung registration retained until client verifies the new account.
- Verification correction: account creation, public key and full sudo were successful, but the first effective SSH policy assertion failed: existing key-only rule applied only to limchanyoung; hayeon inherited global PasswordAuthentication=yes / AuthenticationMethods=any. Account password remains locked. Adding a hayeon-specific key-only rule before finalizing.
- Corrected policy with /etc/ssh/sshd_config.d/98-hayeon-key-only.conf; sshd syntax and effective hayeon publickey-only policy verified, SSH service reloaded without terminating sessions. Full sudo validated by visudo and runuser -u hayeon -- sudo -n id -u = 0. Server configuration complete; actual hy-pc private-key login remains unverified. Workbook/handoff synchronization pending.

- Completion: bootstrap and other-PC handoff now document hayeon key-only SSH, full sudo, simultaneous sessions and client verification commands. Workbook updated with seven appended rows and the existing PENDING-HY-PC-SSH-20261128 row updated in place. Reimport preserved all original values outside that authorized pending row; changed records rendered and reviewed. Workbook replaced only after source hash verification.
- Final boundary: server-side account/key/sudo/SSH policy configuration verified; no access to Hayeon private key and no claim of remote-client SSH success. Existing limchanyoung hy-pc key retained pending new-account login success.


## 2026-11-28 NAS storage usage check

- User asked current NAS storage usage. Read-only live SSH df -hT and lsblk verified actual mounts and disk models.
- OS: GIGABYTE GP-AG4500G, /dev/nvme0n1p2 mounted at /, ext4: total 455G, used 110G, available 323G, use 26%.
- NAS data: Crucial CT2000P3PSSD8, /dev/nvme1n1p1 mounted at /mnt/nas, ext4: total 1.8T, used 142G, available 1.6T, use 9%.
- Device numbering differs from older snapshots; identify by model and mount rather than fixed nvme index. No storage or service configuration changed. Values are df -h binary units rounded for display.


## 2026-11-28 NAS Docker usage check

- User asked whether NAS uses Docker. Live docker ps shows one running container: onlyoffice, image onlyoffice/documentserver, host port 8080 to container 80, container 443 not published.
- Main NAS backend msp-backend is online under host PM2 as root; docker, nginx and pm2-root services active. Architecture is hybrid host services plus Docker OnlyOffice, not the whole NAS running in Docker.
- docker system df: 7 images / 6.52GB, one active container / 836.6MB writable size, 14 local volumes / 106.8MB, no build cache. No containers, images, volumes or configuration changed.


## 2026-11-28 Academy/NAS isolation requirement

- User now explicitly requires complete separation between Hayeon academy website and existing NAS project, asking whether Docker alone achieves this.
- Assessment: host Docker shares the Linux kernel and physical resources; separate Linux accounts plus Hayeon host NOPASSWD sudo do not enforce isolation. Earlier all-admin authorization created hayeon with unrestricted host sudo; it remains active.
- Proposed boundary for one physical machine: dedicated VM with its own OS, bounded CPU/RAM/disk, app/DB/nginx/Docker/tunnel and credentials; restrict network access to NAS private services and do not share NAS files or host Docker socket. Hayeon administers the guest only, requiring removal of host administrative access and old limchanyoung shared-key access during a coordinated migration. No such changes performed in this review.
- VM still shares host hardware/power/reboot failures. Separate hardware or externally hosted server is required to separate those failure domains; shared networking must also be considered. Final deployment choice and VM feasibility verification pending.

## 2026-11-28 Full NAS recovery backup

- User authorized sanitized Git recovery documentation, separate DB/files backup and verification. Live capacity: OS 323GiB free, data 142GiB used; destination Windows PC has ~639GiB free. Backup staging is root-only /var/backups/nas-recovery-20261128, outside user data and Git.
- Account separation clarification: physical resource sharing is acceptable; no VM installation or permission changes requested. Starting live precopy; short app/OnlyOffice pause planned only for final sync and consistent DB snapshot. Secrets must remain in encrypted off-NAS archive, not public Git.
- Live precopy completed: /mnt/nas (rsync exit 0).
- Live precopy completed: /home/limchanyoung/my-service-platform (rsync exit 0).
- Live precopy completed: /home/hayeon (rsync exit 0).
- Beginning final consistency window: stopping OnlyOffice, msp-backend and active SMB writes; automatic service restoration is installed in finally block.
- Consistency window ended after 50.2 seconds; service restoration failures: [].
- First final-consistency attempt failed because /home/hayeon changed during rsync verification. Finally handler restored msp-backend, OnlyOffice and SMB with no restoration failures after 50.2 seconds. No SQL dump was accepted and no completed backup claimed. Investigating active Hayeon writers before retry.
- Beginning final consistency window: stopping OnlyOffice, msp-backend and active SMB writes; automatic service restoration is installed in finally block.
- Consistent snapshot captured: final rsync metadata dry-runs clean for user files/project/hayeon; MariaDB all-database logical dump and application table baselines captured; stopped OnlyOffice volume/config snapshot captured.
- Consistency window ended after 52.4 seconds; service restoration failures: [].
- Second consistency attempt succeeded (52.4 seconds); Hayeon writers were paused only during that home copy and resumed, with an independent 90-second resume failsafe. Final rsync dry-runs clean for all three source trees. The immediate post-restart HTTP probe raced application startup and returned before readiness; completing post-snapshot checks without another service interruption.
- Backend readiness retry now HTTP 200; no repeat snapshot interruption required. Exporting immutable Docker images and a Git bundle.
- Backup tooling: official age v1.3.2 Windows/Linux release assets verified against their published SHA-256. Authenticated streaming age encryption selected for large archives; RSA-3072 private identity remains protected with Windows CurrentUser DPAPI. Small encryption/decryption and file/hardlink/symlink/directory verification fixtures passed. No actual recovery private key was printed or committed.
- Isolated restore environment: pulled mariadb:10.11.14, created only nas-restore-verify-20261128 with network none, no host ports, CPU/memory limits and read-only backup mount. Original OnlyOffice container and host database remain separate. Temporary container/volume will be removed after validation.
- Post-window checks: public HTTPS 200; ssh, tailscaled, nginx, docker, SMB and MariaDB active; Hayeon processes resumed (no stopped T states). Git bundle and Docker export are being completed before full validation.
- Private snapshot finalized; next: isolated SQL restore, Git bundle restore/fsck, full snapshot file hashes, encrypted off-NAS transfer and independent archive verification.
- First isolated SQL comparison assertion failed due to a validation-script formatting mismatch: source checksum capture retained its trailing newline while restored checksum capture stripped it. Normalizing only comparison whitespace and rerunning the isolated restore check; production database remains untouched. Snapshot JSON scan found one pre-existing invalid JSON among 54 files; original bytes are preserved and the filename is recorded only in the private backup metadata.
- Isolated MariaDB 10.11.14 restore test passed in network-none temporary container: all application table row counts and extended checksums match the snapshot baseline, mariadb-check --all-databases passed. Production SQL database was not restored into or modified.
- Snapshot SHA-256 manifest completed: 170184 regular files / 164442751476 bytes. Next: encrypt and transfer to Windows, then independently decrypt/read every archived file and compare hashes.
- OnlyOffice isolated restore found a Docker cp path-boundary issue: Nginx symlinks refer to sibling /etc/onlyoffice paths, so copying /etc/nginx alone is rejected. Rebuilding a common /etc tree for the test container; no source backup files or production container were changed.
- Isolated OnlyOffice recovery passed using copies of seven cold volumes and the corrected common /etc configuration tree: healthcheck true and pg_dumpall from restored PostgreSQL data succeeded. Test has no network access or published host ports.
- JSON scan correction: signup_requests.json is a directory (not a malformed JSON file). Initial glob mistakenly included it. Corrected file-only scan: 53 JSON files, 0 invalid; 1 directory with .json suffix skipped. Updated only private JSON validation metadata and its manifest hash/size; all other completed snapshot file hashes retained. Original NAS data was not changed.
- Off-NAS verification complete: encrypted archive SHA-256 matches sender and receiver; independent Windows age decryption verified 170186 regular files / 164442764478 bytes, all recorded ownership/modes and links. Archive SHA-256 eea4b23e871a1719c49a178cd948be561f0e03171eab953876d48261d9bf6c4c.
- Cleanup after verification: only the two named network-none test containers/temporary volumes removed, verified raw staging and isolated Git/OnlyOffice test copies removed. Original NAS files, production MariaDB and original OnlyOffice volumes retained. Existing backend/public HTTP 200, OnlyOffice health true, PM2 online, eight checked services active; nginx syntax valid.
- Recovery scope: file/config/DB backup, not a whole-disk boot image. Windows recovery identity is CurrentUser DPAPI protected and requires this user profile; portable encrypted-key export is available for a separately chosen local passphrase. Full replacement-host boot/E2E restore remains outside this validation.

- Final documentation: sanitized recovery guide, package/runtime inventories, age provenance and verified aggregate backup report are in docs/recovery-20261128. Nine recovery files and workbook XML were scanned for private-key/API/auth-token patterns; none found. Private payloads/keys/dumps are excluded by the recovery directory .gitignore.
- Windows backup location (host chan, user peter): C:\Users\peter\Documents\Codex\2026-11-28\s\outputs\NAS-Recovery-20261128. Encrypted file nas-full-backup.tar.age, 164519634513 bytes; recovery identity recovery-key.dpapi requires this Windows user profile. REPORT.txt and README.txt explain verification and portable encrypted-key export.
- Project workbook: Request_Archive, Patch_Log, Feature_Index, Relation_Map, Code_Map, Do_Not_Break and Generated_Check updated. All existing cell values preserved; seven new rows reopened and visually reviewed. Source hash checked before atomic replacement.
- Completed boundary: Git recovery resources + encrypted off-NAS files/DB/config backup + complete file/ciphertext hash verification + isolated MariaDB/OnlyOffice recovery tests + temporary-data cleanup. No whole-machine boot/E2E recovery claim.
