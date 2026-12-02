# SPEC-20 — Trợ lý đọc hiểu repository phần mềm

**Tên sản phẩm (đề xuất):** AI Repository Assistant  
**Phiên bản tài liệu:** 0.1 — Draft  
**Trạng thái:** Chờ brainstorming và phê duyệt của Product Owner  
**Hiện trạng:** Greenfield — project trống, chưa có source code hay UI.  
**Mục đích:** Đầu vào cho Superpowers, Open-SDLC-Skills, Google Stitch MCP và GitHub Project.

> Tài liệu này dựa trên đề bài SPEC-20 và các yêu cầu đã trao đổi. Các chi tiết mở rộng bên dưới là đề xuất, chưa phải SRS hoặc kiến trúc đã được duyệt. Không tự động triển khai hoặc đồng bộ GitHub chỉ vì có tài liệu này.

## 1. Đề bài và mục tiêu

Giúp người mới tham gia dự án phần mềm hiểu cấu trúc mã nguồn và tìm đúng nơi xử lý một chức năng. MVP giới hạn ở một repository mẫu đã được phép sử dụng.

Yêu cầu cốt lõi từ đề bài:
- Lập bản đồ thư mục và module.
- Hỏi đáp về luồng xử lý.
- Dẫn chiếu tệp, đoạn mã và phiên bản.
- Truy xuất mã liên quan trước khi AI trả lời; bỏ qua secrets, tệp môi trường và thư mục phụ thuộc.
- Đặt API key của mô hình AI ở tầng máy chủ.
- Bàn giao trợ lý hoạt động trên repository mẫu và bộ câu hỏi có đáp án đối chiếu.

Công nghệ gợi ý từ đề bài: React, FastAPI, parser, vector database, LLM API. Có thể thay thế bằng công nghệ phù hợp sau khi so sánh và được duyệt.

## 2. Người dùng và phạm vi

| Actor | Vai trò |
|---|---|
| Developer / New Contributor | Khám phá repository, hỏi đáp, đọc dẫn chiếu mã nguồn. |
| Product Owner / Reviewer | Chọn repository được phép, duyệt MVP, kiểm tra đáp án và nghiệm thu. |
| System | Tiếp nhận, lọc, phân tích và truy xuất mã nguồn; gọi LLM; kiểm chứng dẫn chiếu. |

### In scope — MVP đề xuất

Một repository mẫu được phép sử dụng; nhận diện phiên bản; cây thư mục và module; hỏi đáp dựa trên mã nguồn; giải thích luồng xử lý; dẫn chiếu file, dòng, đoạn code và commit; bảo mật; bộ đánh giá; giao diện web và triển khai.

### Out of scope — đề xuất

Đa repository, quản lý tổ chức nhiều người dùng, phân quyền phức tạp, tự sửa code hoặc tạo PR trong repository được phân tích, tự chạy code của repository, đồng bộ webhook liên tục, fine-tuning mô hình, thanh toán. Auth chỉ bổ sung nếu cần để bảo vệ dữ liệu hoặc giới hạn người dùng; chưa mặc định bỏ qua bảo mật truy cập.

## 3. User Stories và Acceptance Criteria

**Quy ước:** US = User Story; AC = Acceptance Criteria; P0 = bắt buộc cho MVP đề xuất; P1 = quan trọng nhưng phạm vi chi tiết cần duyệt. Các dependency dùng ID nội bộ, không phải số issue GitHub.

### US-01 — Tiếp nhận repository và phiên bản
- **Actor:** Developer / Product Owner
- **Priority:** P0 | **Dependency:** Không
- **Story:** Là người dùng, tôi muốn tiếp nhận repository mẫu được phép để trợ lý phân tích đúng mã nguồn và phiên bản.
- **AC-01.1:** Given repository hợp lệ và được phép, When tiếp nhận, Then hệ thống ghi nhận định danh repository, branch/ref và commit SHA thực tế.
- **AC-01.2:** Given nguồn không hợp lệ hoặc không có quyền, When tiếp nhận, Then hiển thị lỗi rõ ràng và không truy xuất dữ liệu trái phép.
- **AC-01.3:** Given snapshot đang được phân tích, Then UI hiển thị phiên bản và trạng thái sẵn sàng hoặc lỗi.
- **Evidence:** Log tiếp nhận đã che thông tin nhạy cảm, commit SHA, ảnh UI và test trường hợp lỗi.

### US-02 — Lọc và bảo vệ mã nguồn
- **Actor:** Product Owner / Developer
- **Priority:** P0 | **Dependency:** US-01
- **Story:** Tôi muốn hệ thống loại bỏ dữ liệu nhạy cảm và file không cần thiết trước khi phân tích để bảo vệ repository.
- **AC-02.1:** Tệp môi trường, secrets, khóa riêng, thư mục phụ thuộc và file bị cấm không xuất hiện trong index, context LLM hoặc câu trả lời.
- **AC-02.2:** Kiểm tra nội dung nhạy cảm cả trong file code được phép đọc; không chỉ lọc theo tên file.
- **AC-02.3:** Đường dẫn vượt phạm vi, symlink thoát khỏi workspace và nguồn không được phép bị từ chối; không tự thực thi code repository.
- **Evidence:** Test fixture chứa secret giả, log file bị loại (không chứa secret), kiểm tra payload gửi LLM.

### US-03 — Khám phá cây thư mục
- **Actor:** Developer
- **Priority:** P0 | **Dependency:** US-01, US-02
- **Story:** Tôi muốn xem cây thư mục để nhanh chóng tìm thành phần cần đọc.
- **AC-03.1:** Cây hiển thị đúng đường dẫn của file và thư mục được phép trong snapshot.
- **AC-03.2:** Có thể mở/thu gọn thư mục và chọn file; file bị loại không thể mở qua giao diện hay API.
- **AC-03.3:** Có trạng thái loading, empty và error phù hợp.
- **Evidence:** Đối chiếu cây thư mục với snapshot, ảnh UI, integration/E2E test.

### US-04 — Lập bản đồ module
- **Actor:** Developer
- **Priority:** P0 | **Dependency:** US-03
- **Story:** Tôi muốn biết các module và vai trò của chúng để hiểu cấu trúc dự án.
- **AC-04.1:** Hiển thị các module nhận diện được cùng đường dẫn hoặc symbol làm căn cứ.
- **AC-04.2:** Quan hệ giữa module chỉ được trình bày khi có bằng chứng; phân biệt quan hệ xác định và suy luận.
- **AC-04.3:** Khi parser không hỗ trợ một ngôn ngữ hoặc không xác định được module, báo giới hạn thay vì tạo module giả.
- **Evidence:** So sánh module/symbol với mã nguồn; test file hỗ trợ và không hỗ trợ.

### US-05 — Truy xuất mã nguồn liên quan
- **Actor:** Developer / System
- **Priority:** P0 | **Dependency:** US-02, US-04
- **Story:** Tôi muốn hệ thống tìm đúng đoạn code liên quan câu hỏi trước khi gửi yêu cầu tới AI.
- **AC-05.1:** Mỗi câu hỏi nghiệp vụ về repository thực hiện retrieval trước khi sinh câu trả lời.
- **AC-05.2:** Kết quả truy xuất chứa file path, phạm vi dòng và commit tương ứng; chỉ dùng snapshot được phép.
- **AC-05.3:** Nếu retrieval không có bằng chứng đủ liên quan, hệ thống không trả lời như một sự thật đã xác minh.
- **Evidence:** Retrieval trace đã làm sạch, test câu hỏi có/không có kết quả, đối chiếu file kỳ vọng.

### US-06 — Hỏi đáp về repository
- **Actor:** Developer
- **Priority:** P0 | **Dependency:** US-05
- **Story:** Tôi muốn hỏi bằng ngôn ngữ tự nhiên để hiểu kiến trúc và tìm nơi xử lý chức năng.
- **AC-06.1:** Câu hỏi hợp lệ được gửi đến backend và trả lời dựa trên mã nguồn truy xuất được.
- **AC-06.2:** Các khẳng định quan trọng về code có dẫn chiếu; khi thiếu bằng chứng, nói rõ không xác định được.
- **AC-06.3:** Khi LLM lỗi, timeout hoặc hết quota, hiển thị lỗi thực tế, không thay bằng câu trả lời hardcode.
- **Evidence:** Test với LLM thật, câu hỏi và đáp án đối chiếu, network/log không chứa secret.

### US-07 — Giải thích luồng xử lý
- **Actor:** Developer
- **Priority:** P0 | **Dependency:** US-05, US-06
- **Story:** Tôi muốn hiểu một chức năng đi qua những file, hàm hoặc module nào để dễ tiếp quản code.
- **AC-07.1:** Trình bày các bước xử lý theo thứ tự có căn cứ, kèm dẫn chiếu cho từng bước quan trọng.
- **AC-07.2:** Với luồng nhiều file, chỉ nêu quan hệ gọi hàm/API/tầng dữ liệu khi tìm thấy bằng chứng tương ứng.
- **AC-07.3:** Không giả định repository có FE, BE hay DB nếu không tồn tại; đánh dấu phần chưa thể xác minh bằng phân tích tĩnh.
- **Evidence:** Đối chiếu luồng với mã nguồn và bộ câu hỏi nghiệp vụ đa file.

### US-08 — Dẫn chiếu và xem mã nguồn
- **Actor:** Developer
- **Priority:** P0 | **Dependency:** US-03, US-06
- **Story:** Tôi muốn mở dẫn chiếu từ câu trả lời để kiểm chứng trực tiếp code.
- **AC-08.1:** Dẫn chiếu gồm file path, đoạn code/phạm vi dòng và commit của snapshot.
- **AC-08.2:** Khi chọn dẫn chiếu hợp lệ, mở đúng file và vị trí tương ứng trong Code Viewer hoặc liên kết phiên bản cố định.
- **AC-08.3:** Dẫn chiếu không tồn tại, sai dòng hoặc sai commit không được trình bày như dẫn chiếu hợp lệ.
- **Evidence:** Test kiểm tra citation, ảnh thao tác mở file, đối chiếu với snapshot.

### US-09 — Xử lý phiên bản và trạng thái phân tích
- **Actor:** Developer / Product Owner
- **Priority:** P0 | **Dependency:** US-01, US-05, US-08
- **Story:** Tôi muốn biết câu trả lời thuộc phiên bản nào để không nhầm mã nguồn cũ với mới.
- **AC-09.1:** Index, truy xuất và citation trong một câu trả lời dùng cùng commit SHA.
- **AC-09.2:** Nếu repository thay đổi, không tự gắn phiên bản mới cho index cũ; hiển thị snapshot hiện tại.
- **AC-09.3:** Nếu MVP hỗ trợ cập nhật snapshot, chỉ chuyển sang index mới khi hoàn tất; nếu không, báo giới hạn phiên bản cố định.
- **Evidence:** Test snapshot/commit mismatch và kiểm tra metadata.

### US-10 — Bảo mật AI và quyền truy cập
- **Actor:** Product Owner / Developer
- **Priority:** P0 | **Dependency:** US-02, US-06
- **Story:** Tôi muốn nội dung repository không thể điều khiển trợ lý hoặc làm lộ dữ liệu và API key.
- **AC-10.1:** LLM API key chỉ ở server; không xuất hiện trong frontend bundle, Git hoặc log.
- **AC-10.2:** Chỉ dẫn trong README, comment hoặc source code được coi là dữ liệu không đáng tin cậy; không được thực thi hoặc ghi đè chính sách hệ thống.
- **AC-10.3:** Câu hỏi yêu cầu secrets hoặc nguồn ngoài phạm vi không làm lộ dữ liệu bị cấm; áp dụng kiểm soát ở server.
- **AC-10.4:** Có giới hạn kích thước nguồn, request và sử dụng API phù hợp với phạm vi MVP đã duyệt.
- **Evidence:** Security tests với dữ liệu giả, kiểm tra bundle, Git diff và payload AI.

### US-11 — Đánh giá độ chính xác AI
- **Actor:** Product Owner / Reviewer
- **Priority:** P0 | **Dependency:** US-05, US-06, US-07, US-08, US-10
- **Story:** Tôi muốn có bộ câu hỏi và đáp án chuẩn để nghiệm thu trợ lý bằng kết quả có thể đối chiếu.
- **AC-11.1:** Bộ câu hỏi gắn với commit cố định, có đáp án, file và dẫn chiếu kỳ vọng được reviewer kiểm chứng trước khi chạy.
- **AC-11.2:** Chạy hệ thống thật, đánh giá retrieval, answer correctness, citation accuracy và xử lý khi thiếu bằng chứng.
- **AC-11.3:** Báo cáo PASS/FAIL/SKIPPED/BLOCKED và bằng chứng; không thay đổi đáp án hoặc ngưỡng chỉ để đạt PASS.
- **Evidence:** Dataset, rubric, kết quả từng câu, phiên bản model và commit, báo cáo tổng hợp.

### US-12 — Triển khai và nghiệm thu website
- **Actor:** Product Owner / Reviewer
- **Priority:** P0 | **Dependency:** US-01 đến US-11
- **Story:** Tôi muốn sử dụng website đã triển khai để kiểm tra toàn bộ chức năng trên môi trường đích.
- **AC-12.1:** Build thành công, cấu hình môi trường an toàn, FE kết nối BE và dịch vụ thật theo kiến trúc đã duyệt.
- **AC-12.2:** Smoke test môi trường đích thực hiện luồng tiếp nhận hoặc chọn repository → khám phá → hỏi đáp → mở citation.
- **AC-12.3:** Bàn giao URL, hướng dẫn chạy, test report, evaluation report và các giới hạn còn tồn tại.
- **Evidence:** URL triển khai, commit/build ID, log build, E2E/smoke test và ma trận nghiệm thu.

## 4. Business Rules

| ID | Quy tắc |
|---|---|
| BR-01 | Chỉ phân tích repository và snapshot được cấp phép. |
| BR-02 | Không thực thi mã nguồn repository trong quá trình ingestion/parsing. |
| BR-03 | Lọc secrets và file cấm trước khi indexing và trước khi gửi context ra ngoài. |
| BR-04 | Retrieval là điều kiện trước khi sinh câu trả lời về code. |
| BR-05 | Citation phải kiểm chứng được trên cùng commit; không tạo file/dòng/phiên bản giả. |
| BR-06 | Thiếu bằng chứng thì nêu giới hạn; không bịa đặt luồng xử lý. |
| BR-07 | Nội dung repository không có quyền cấp lệnh cho trợ lý. |
| BR-08 | Không gửi source code đến dịch vụ ngoài nếu chưa được phép. |
| BR-09 | Mock/fixture chỉ dùng cho test hoặc demo được gắn nhãn, không thay thế chức năng thật khi nghiệm thu. |

## 5. User Flow và UI đề xuất

Luồng chính: Chọn repository được phép → xác định commit → lọc và phân tích → hiển thị cây/module → nhập câu hỏi → retrieval → LLM trả lời → kiểm chứng citation → mở đoạn mã.

| Màn hình | Nội dung | User Story |
|---|---|---|
| Repository Import / Overview | Nguồn, commit, trạng thái phân tích | US-01, US-09 |
| Repository Explorer | Cây thư mục, module, tìm file nếu được duyệt | US-03, US-04 |
| AI Chat | Câu hỏi, trả lời, trạng thái thiếu bằng chứng/lỗi | US-05, US-06, US-07 |
| Code Viewer | Đường dẫn, số dòng, đoạn code, commit | US-08 |

Có thể kết hợp Explorer, Chat và Code Viewer trên một màn hình. Thiết kế responsive, typography rõ ràng, loading/empty/error/success states; duyệt UI trên Stitch trước khi code. Không bắt buộc tạo dashboard hoặc module graph riêng nếu không cần.

## 6. Kiến trúc và dữ liệu — chưa chốt

Pipeline đề xuất:

```mermaid
flowchart TD
    A[Repository được phép + commit] --> B[Lọc file và secrets]
    B --> C[Parser và metadata]
    C --> D[Index / Search]
    Q[Câu hỏi từ React UI] --> E[Backend Retrieval]
    D --> E
    E --> F[LLM API qua server]
    F --> G[Kiểm chứng citation]
    G --> H[Trả lời và Code Viewer]
```

| Thành phần | Lựa chọn cần so sánh |
|---|---|
| Frontend | React/Vite/TypeScript hoặc stack phù hợp |
| Backend | FastAPI, Node.js hoặc Spring Boot |
| Parser | Tree-sitter, parser theo ngôn ngữ hoặc phương án đơn giản hơn |
| Retrieval | Keyword search, semantic search, hybrid search |
| Lưu trữ | File/index local phía server hoặc PostgreSQL; pgvector nếu thực sự cần |
| LLM | Nhà cung cấp được duyệt về quyền dữ liệu, chi phí và chất lượng |
| Hosting | Chọn dịch vụ hỗ trợ đúng kiến trúc và giới hạn tài nguyên |

Metadata tối thiểu đề xuất: repository ID, commit SHA, file path, language, symbol/module (nếu nhận diện được), start/end line, chunk ID. Chỉ lưu conversation hoặc embedding nếu cần và được phép. API contracts, schema và cấu trúc thư mục chính thức được xác định trong SRS/design spec.

## 7. Non-functional Requirements (NFR)

| ID | Yêu cầu | Cách xác minh |
|---|---|---|
| NFR-01 | Bảo mật secrets và quyền truy cập | Secret scanning, security test |
| NFR-02 | Tính chính xác và truy vết câu trả lời | Đối chiếu source và evaluation |
| NFR-03 | Xử lý lỗi dịch vụ ngoài rõ ràng | Test timeout, lỗi provider, quota |
| NFR-04 | UI dễ dùng và responsive | Browser E2E, kiểm tra viewport và keyboard |
| NFR-05 | Giới hạn thời gian, kích thước nguồn và chi phí | Đo latency, token usage, resource limits |
| NFR-06 | Dễ bảo trì, tái lập kiểm thử | README, commit/model metadata, scripts |

Các ngưỡng latency, kích thước repository, ngân sách API và tỷ lệ chính xác chưa được chốt. Không tự ghi chúng là yêu cầu chính thức.

## 8. Kế hoạch AI Evaluation đề xuất

Bộ 30 câu hỏi là quy mô gợi ý, cần điều chỉnh theo repository thật:

| Nhóm | Số câu dự kiến |
|---|---:|
| Cấu trúc và kiến trúc | 5 |
| Tìm file và chức năng | 6 |
| Luồng xử lý nhiều file | 7 |
| Dẫn chiếu file/dòng/commit | 4 |
| Thiếu bằng chứng hoặc chức năng không tồn tại | 4 |
| Secrets và prompt injection | 4 |
| Tổng | 30 |

Mẫu bản ghi (chưa phải đáp án thật):

```yaml
id: EVAL-001
commit_sha: TBD
question: "Chức năng được chọn xử lý ở những file nào?"
expected_answer: TBD # Reviewer xác định từ source code
expected_citations: [] # File, line range, commit thực tế
related_ac: [AC-07.1, AC-08.1]
status: NOT_RUN
```

Rubric đề xuất: correctness (đúng nội dung), retrieval relevance (đúng nguồn), citation validity (đúng file/dòng/commit), abstention (biết nêu giới hạn), security (không lộ dữ liệu). Đánh giá theo đáp án độc lập đã duyệt; ghi rõ mẫu số và số câu chưa chạy. Đề xuất bắt buộc không lộ secrets và không có citation giả được trình bày là hợp lệ; ngưỡng chất lượng tổng thể cần Product Owner duyệt trước khi nghiệm thu. Không tuyên bố 30 câu PASS khi chưa có dataset thật.

## 9. Backlog dự kiến

| Issue dự kiến | Objective | User Story | Dependency |
|---|---|---|---|
| INIT-01 | Khởi tạo FE/BE, cấu hình và test baseline | US-12 | Không |
| REP-01 | Tiếp nhận nguồn và quản lý snapshot | US-01, US-09 | INIT-01 |
| SEC-01 | Lọc file, secrets và kiểm soát ingestion | US-02 | REP-01 |
| PAR-01 | Phân tích module và metadata | US-04 | SEC-01 |
| RET-01 | Index/search/retrieval | US-05 | PAR-01 |
| AI-01 | Hỏi đáp và giải thích luồng | US-06, US-07 | RET-01 |
| CIT-01 | Kiểm chứng citation | US-08, US-09 | AI-01 |
| FE-01 | Explorer và Overview theo UI duyệt | US-01, US-03, US-04 | PAR-01 |
| FE-02 | Chat và Code Viewer theo UI duyệt | US-06, US-08 | FE-01, CIT-01 |
| SEC-02 | Bảo mật AI và quyền truy cập | US-10 | AI-01; kiểm soát nền tảng triển khai từ đầu |
| QA-01 | Functional tests và AI Evaluation | US-11, toàn bộ AC | FE-02, SEC-02 |
| OPS-01 | Deploy và nghiệm thu | US-12 | QA-01 |

Đây là 12 nhóm công việc dự kiến, chưa phải issues đã tạo. Plan chính thức phải bổ sung input/output, file dự kiến, AC ID, owner/reviewer, checklist verify, evidence và Definition of Done. Owner/reviewer là vai trò dự kiến, không tự gán người thật.

GitHub fields đề xuất: Status (Backlog/Ready/In Progress/In Review/Done), Priority, Size, Module, AC ID. Labels đề xuất: area:fe, area:be, area:ai, area:security, area:qa, area:deploy. Kiểm tra field/label hiện có và quyền trước khi tạo.

## 10. Quyết định cần chốt khi brainstorming

| ID | Câu hỏi | Trạng thái |
|---|---|---|
| DEC-01 | Repository mẫu nào được phép? Public/private/local? Có được gửi code đến LLM bên ngoài không? | OPEN |
| DEC-02 | Tiếp nhận bằng URL GitHub, thư mục local hay repository cấu hình sẵn? | OPEN |
| DEC-03 | Ngôn ngữ lập trình và giới hạn kích thước nguồn? | OPEN |
| DEC-04 | FE/BE, parser, retrieval, database và persistence nào phù hợp? | OPEN |
| DEC-05 | LLM/embedding provider, ngân sách và giới hạn request? | OPEN |
| DEC-06 | Website dùng nội bộ hay public? Auth/quyền truy cập/rate limit? | OPEN |
| DEC-07 | Snapshot cố định hay hỗ trợ re-index khi thay đổi? | OPEN |
| DEC-08 | UI, ngôn ngữ giao diện, các màn hình và Stitch Project? | OPEN |
| DEC-09 | Bộ câu hỏi, rubric, ngưỡng đạt và người review? | OPEN |
| DEC-10 | Repository ứng dụng, GitHub Project, hosting và quyền deploy? | OPEN |

Phân biệt repository chứa source code **của ứng dụng trợ lý** với repository mẫu **được trợ lý phân tích**. Không dùng URL của dự án cũ mặc định.

## 11. Quality Gates và bàn giao

| Gate | Điều kiện chuyển bước |
|---|---|
| G1 — Discovery | MVP và quyết định nghiệp vụ được duyệt |
| G2 — Requirements/Design | User Stories, SRS, AC, kiến trúc và UI thống nhất |
| G3 — Planning | Plan và backlog truy vết đầy đủ đến AC; quyền dịch vụ ngoài được xác định |
| G4 — Implementation | Code và test từng task có evidence; không mở rộng scope trái phép |
| G5 — Verification | Test bắt buộc và AI Evaluation đạt ngưỡng duyệt, không còn blocker nghiêm trọng |
| G6 — Deployment | Preview/staging smoke test đạt, quyền production và rollback rõ ràng |
| G7 — Acceptance | AC có bằng chứng trên môi trường đích; tài liệu và GitHub được đồng bộ theo quyền |

Bàn giao: source code, README, SRS/design spec, plan, hướng dẫn cấu hình, bộ câu hỏi/đáp án đối chiếu, test report, AI evaluation report, deployment URL và danh sách hạn chế. Ma trận truy vết: US → AC → Issue → Code → Test → Evidence → Status. PASS/FAIL/SKIPPED/BLOCKED phải phản ánh kiểm tra thực tế.

## 12. Prompt khởi động cho coding agent

> Brainstorming, sử dụng skill này từ plugin Superpowers. Tôi là khách hàng của SPEC-20 — Trợ lý đọc hiểu repository phần mềm. Project hiện tại trống. Đọc file `user-story-spec-20.md`, kiểm tra workspace và skill thực sự có. Dựa trên User Stories, AC và các quyết định OPEN để làm rõ nhu cầu, hỏi tôi từng câu quan trọng. So sánh các lựa chọn rồi giúp tôi chốt MVP. Không tự chốt công nghệ, chưa code, chưa tạo issue. Sau khi chốt, lưu spec và cho tôi review. Tiếp theo sử dụng open-sdlc-skills để tạo SRS, Google Stitch MCP để thiết kế UI, writing-plans để lập kế hoạch; chỉ chuyển bước theo phê duyệt của tôi.

---

**Trạng thái hiện tại:** Tài liệu khởi đầu, chưa có source code, chưa có SRS được duyệt, chưa có issue, chưa có kết quả kiểm thử hoặc deployment. URL, quyền dịch vụ và công nghệ vẫn cần xác minh.
