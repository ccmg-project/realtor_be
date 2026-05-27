# Đặc Tả Yêu Cầu Phần Mềm
# Software Requirement Specification (SRS)

**Dự án:** ReaPilot – Realtor AI Copilot  
**Phiên bản:** 1.0  
**Ngày lập:** 24/05/2026  
**Trạng thái:** Draft – MVP Release  

---

## Mục Lục

1. [Giới thiệu (Introduction)](#1-giới-thiệu-introduction)
2. [Mô tả tổng thể (Overall Description)](#2-mô-tả-tổng-thể-overall-description)
3. [Yêu cầu người dùng (User Requirements)](#3-yêu-cầu-người-dùng-user-requirements)
4. [Yêu cầu chức năng (Functional Requirements)](#4-yêu-cầu-chức-năng-functional-requirements)
5. [Yêu cầu phi chức năng (Non-Functional Requirements)](#5-yêu-cầu-phi-chức-năng-non-functional-requirements)
6. [Các yêu cầu khác (Other Requirements)](#6-các-yêu-cầu-khác-other-requirements)

---

## 1. Giới Thiệu (Introduction)

### 1.1. Mục đích tài liệu (Purpose)

Tài liệu này đặc tả đầy đủ các yêu cầu phần mềm của hệ thống **ReaPilot (Realtor AI Copilot)** – nền tảng hỗ trợ môi giới bất động sản thông minh dựa trên công nghệ AI. Tài liệu được xây dựng để phục vụ các bên liên quan sau:

- **Hội đồng phản biện học thuật**: Cung cấp cơ sở đánh giá tính hoàn chỉnh và tính khả thi của đề tài đồ án.
- **Nhóm phát triển**: Làm căn cứ thiết kế, hiện thực hóa và kiểm thử từng tính năng theo đúng yêu cầu đã đặc tả.
- **Người dùng cuối tiềm năng**: Làm tài liệu tham khảo để đánh giá mức độ phù hợp của giải pháp với nghiệp vụ thực tế.

### 1.2. Phạm vi hệ thống (Scope)

**ReaPilot** là một ứng dụng Web SaaS đa thuê (Multi-tenant SaaS) hỗ trợ toàn diện quy trình nghiệp vụ của nhà môi giới (Broker) bất động sản. Hệ thống tập trung vào ba mảng cốt lõi:

1. **CRM thông minh**: Quản lý hồ sơ khách hàng, theo dõi hành trình tư vấn và lịch sử tương tác.
2. **Giỏ hàng bất động sản số**: Quản lý danh mục Listing bất động sản với khả năng tìm kiếm lai (Hybrid Search) kết hợp ngôn ngữ tự nhiên.
3. **Trợ lý AI có ngữ cảnh**: Hỗ trợ broker tư vấn khách hàng thông qua luồng hội thoại điều phối bởi LangGraph, tích hợp bộ nhớ dài hạn Mem0 và nhận định định giá thông minh.

Hệ thống **không** bao gồm: xử lý giao dịch tài chính, ký hợp đồng số, tự động cào dữ liệu từ các sàn ngoài, hay ứng dụng di động gốc (Native Mobile App).

### 1.3. Định nghĩa và từ viết tắt (Definitions & Abbreviations)

| Thuật ngữ | Định nghĩa |
|---|---|
| **SRS** | Software Requirement Specification – Đặc tả yêu cầu phần mềm |
| **Broker** | Nhà môi giới bất động sản – người dùng chính của hệ thống |
| **Tenant** | Một sàn giao dịch bất động sản đăng ký sử dụng nền tảng |
| **Listing** | Bất động sản được đăng trong giỏ hàng của sàn |
| **CRM** | Customer Relationship Management – Quản lý quan hệ khách hàng |
| **LLM** | Large Language Model – Mô hình ngôn ngữ lớn (Google Gemini) |
| **RAG** | Retrieval-Augmented Generation – Sinh văn bản tăng cường bằng truy xuất |
| **RBAC** | Role-Based Access Control – Phân quyền dựa trên vai trò |
| **JWT** | JSON Web Token – Cơ chế xác thực không trạng thái |
| **RRF** | Reciprocal Rank Fusion – Thuật toán hợp nhất kết quả tìm kiếm |
| **MVP** | Minimum Viable Product – Sản phẩm khả dụng tối thiểu |
| **API** | Application Programming Interface |
| **CRUD** | Create, Read, Update, Delete |

### 1.4. Tài liệu tham chiếu (References)

- Realtor AI Copilot – High-Level Requirements (HLR): `docs/Realtor_AI_HLR.md`
- Realtor AI Copilot – Design Reference: `reference/realtor_ai_copilot_design_reference.md`
- FastAPI Framework Documentation: https://fastapi.tiangolo.com
- LangGraph Documentation: https://langchain-ai.github.io/langgraph
- Qdrant Vector Database Documentation: https://qdrant.tech/documentation
- Mem0 Long-Term Memory Documentation: https://docs.mem0.ai

---

## 2. Mô Tả Tổng Thể (Overall Description)

### 2.1. Tổng quan sản phẩm (Product Overview)

ReaPilot (Realtor AI Copilot) là một nền tảng SaaS (Software-as-a-Service) toàn diện được thiết kế đặc biệt để hỗ trợ các sàn giao dịch bất động sản và các nhà môi giới độc lập tại Việt Nam trong việc số hóa và tối ưu hóa hoạt động tư vấn hàng ngày. Được xây dựng dựa trên kiến trúc phân tầng với React.js (Frontend), FastAPI (Backend), PostgreSQL, Cơ sở dữ liệu Vector Qdrant, LangGraph và Mem0, ReaPilot tập trung vào việc tập trung hóa hai quy trình nghiệp vụ quan trọng: Quản lý Giỏ hàng (Listing Portfolio Management) và Quản lý Quan hệ Khách hàng (CRM), đồng thời tích hợp các khả năng Trí tuệ Nhân tạo (AI) tiên tiến. Bằng cách tích hợp công cụ Tìm kiếm Lai (Hybrid Search) bằng ngôn ngữ tự nhiên, Trợ lý ảo (AI Chat Copilot) có khả năng hiểu ngữ cảnh được điều phối bởi LangGraph, và hệ thống bộ nhớ dài hạn qua Mem0, ReaPilot hướng tới việc thay thế các quy trình thủ công rời rạc — như theo dõi giỏ hàng trên bảng tính, ghi chép nhu cầu khách hàng thủ công và soạn thảo tư vấn lặp đi lặp lại — bằng một giải pháp hợp nhất, dựa trên dữ liệu. Điều này đảm bảo trải nghiệm liền mạch cho các Môi giới (Broker), Quản trị viên Sàn (Tenant Admin) và Quản trị viên Hệ thống (Super Admin), từ đó nâng cao tỷ lệ chốt giao dịch và hiệu suất tổ chức trên toàn chuỗi giá trị bất động sản.

**Mục tiêu chính (Key Objectives):**

Hệ thống được phát triển nhằm đạt được các mục tiêu chiến lược sau:

1. **Chuyển đổi số hoạt động môi giới (Digital Transformation of Brokerage Operations):** Hợp nhất các giỏ hàng bất động sản, hồ sơ khách hàng và hoạt động tư vấn rời rạc vào một nền tảng SaaS tập trung duy nhất nhằm đảm bảo tính nhất quán của dữ liệu, khả năng truy cập và sự cách ly dữ liệu giữa các sàn giao dịch (Tenant).
2. **Tối ưu hóa và Tự động hóa quy trình (Process Optimization & Automation):** Tự động hóa các tác vụ vận hành tốn thời gian như phân tích truy vấn ngôn ngữ tự nhiên, đồng bộ chỉ mục vector, tóm tắt hội thoại và nhập hàng loạt listing từ file Excel/JSON để giảm thiểu nỗ lực thủ công và sai sót của con người.
3. **Hỗ trợ ra quyết định dựa trên AI (AI-Driven Decision Support):** Tận dụng các Mô hình Ngôn ngữ Lớn (Google Gemini) và công cụ Tìm kiếm Lai kết hợp bộ lọc SQL với độ tương đồng vector của Qdrant để cung cấp các gợi ý khách quan, hiểu ngữ cảnh — bao gồm tự động khớp bất động sản dựa trên truy vấn ngôn ngữ tự nhiên và đánh giá giá thông minh (Rẻ / Hợp lý / Đắt) dựa trên so sánh thị trường khu vực.
4. **Bộ nhớ ngữ cảnh xuyên suốt (Persistent Contextual Memory):** Sử dụng dịch vụ bộ nhớ dài hạn Mem0 để tự động trích xuất và lưu giữ các sở thích và hành vi của khách hàng qua các phiên trò chuyện, cho phép môi giới nhận được những thông tin cá nhân hóa, tích lũy mà không cần phải nhập lại ngữ cảnh khách hàng thủ công cho mỗi cuộc hội thoại.
5. **Báo cáo và Quản trị dựa trên dữ liệu (Data-Driven Reporting & Governance):** Cung cấp cho Quản trị viên Sàn và Quản trị viên Hệ thống các phân tích theo thời gian thực về hoạt động của môi giới, lượng token LLM tiêu thụ và việc sử dụng tài nguyên hệ thống, cũng như nhật ký kiểm toán (audit log) đầy đủ của tất cả các thay đổi dữ liệu quan trọng để hỗ trợ quản trị và lập kế hoạch chiến lược.
6. **Kiến trúc đa thuê bao an toàn (Secure Multi-Tenant Architecture):** Triển khai sự cách ly dữ liệu nghiêm ngặt giữa các tenant thông qua việc bắt buộc kiểm tra `tenant_id` ở mọi lớp truy cập dữ liệu, kết hợp với xác thực JWT và Kiểm soát truy cập dựa trên vai trò (RBAC) để đảm bảo dữ liệu của mỗi sàn giao dịch hoàn toàn riêng tư và được bảo vệ.

**Các tính năng chính (Key Features):**

Nền tảng ReaPilot cung cấp một bộ tính năng mạnh mẽ được điều chỉnh cho các vai trò người dùng khác nhau:

*Quản lý Giỏ hàng (Listing Portfolio Management):*
- Quản lý danh sách bất động sản tập trung với các thao tác CRUD đầy đủ và hỗ trợ xóa mềm (soft-delete).
- Nhập hàng loạt listing từ file Excel (.xlsx) và JSON kèm theo báo cáo kết quả từng dòng (tạo mới / cập nhật / bỏ qua / thất bại).
- Tự động đồng bộ nội dung listing (tiêu đề, mô tả, địa chỉ, thẻ tags) vào Cơ sở dữ liệu Vector Qdrant dưới dạng biểu diễn ngữ nghĩa (semantic embeddings), cho phép truy xuất bằng ngôn ngữ tự nhiên ngay sau khi tạo.
- Huy hiệu thông minh đánh giá giá (Price intelligence badge: Rẻ / Hợp lý / Đắt) trên mỗi listing, được tính toán bằng cách so sánh đơn giá trên m² của listing với mức trung bình của các bất động sản tương tự trong khu vực.

*Công cụ Tìm kiếm Lai AI (AI Hybrid Search Engine):*
- Giao diện truy vấn ngôn ngữ tự nhiên: Môi giới nhập các câu truy vấn tự do bằng tiếng Việt (ví dụ: *"tìm nhà 3 phòng ngủ dưới 3 tỷ ở Thủ Đức"*); hệ thống sử dụng LLM để tự động trích xuất các bộ lọc cứng và từ khóa ngữ nghĩa.
- Tìm kiếm luồng kép: Lọc cấu trúc SQL trên PostgreSQL chạy đồng thời với tìm kiếm tương đồng cosine vector trên Qdrant, kết quả được loại bỏ trùng lặp và gộp lại để tối đa hóa độ bao phủ (recall) và độ chính xác (precision).
- Ghi log truy vấn tìm kiếm và thu thập phản hồi để hỗ trợ cải thiện thứ hạng trong tương lai.

*Quản lý Khách hàng & Theo dõi Nhu cầu (Client CRM & Preference Tracking):*
- Quản lý hồ sơ khách hàng với thông tin liên hệ, theo dõi phễu trạng thái giao dịch (Mới → Đã liên hệ → Có tiềm năng → Đang thương lượng → Đã chốt / Hủy) và giới hạn ngân sách.
- Lưu trữ cấu trúc sở thích (`preference_json`) nắm bắt các khu vực ưa thích, loại bất động sản, khoảng ngân sách và yêu cầu đặc biệt, tự động được đưa vào ngữ cảnh trò chuyện AI.
- Dòng thời gian tương tác (Interaction timeline) ghi lại tất cả các listing đã gửi và ghi chú của môi giới để có lịch sử chăm sóc đầy đủ.

*Trợ lý Chat AI có ngữ cảnh (Context-Aware AI Chat Copilot):*
- Quy trình hội thoại nhiều lượt được điều phối bởi LangGraph với việc định tuyến có điều kiện dựa trên ý định (chào hỏi / tìm kiếm / tư vấn / thông tin khách hàng / kiểm tra giá).
- Tự động tập hợp ngữ cảnh: mỗi phản hồi của AI được dựa trên lịch sử trò chuyện gần đây của môi giới, hồ sơ khách hàng được đính kèm, các listing bất động sản có liên quan và ký ức dài hạn từ Mem0.
- Tự động tóm tắt hội thoại được kích hoạt sau mỗi 10 tin nhắn để duy trì cửa sổ ngữ cảnh (context window) nhỏ gọn, ổn định cho LLM.
- Hỗ trợ phản hồi luồng (streaming) cho trải nghiệm tương tác thời gian thực.

*Bộ nhớ AI Dài hạn (Long-Term AI Memory - Mem0):*
- Tự động trích xuất sự thật (fact extraction) từ mỗi lượt trò chuyện: sở thích của khách hàng và các tín hiệu hành vi (ví dụ: "không thích hẻm cụt", "thích nhà hướng Đông") được xác định và lưu trữ mà không cần sự can thiệp của môi giới.
- Truy xuất bộ nhớ liên phiên: những ký ức liên quan được tự động xuất hiện ở đầu mỗi phiên trò chuyện mới sử dụng tìm kiếm ngữ nghĩa, mang lại sự liên tục qua các tương tác.

*Quản trị & Phân tích (Administration & Analytics):*
- Thiết lập sàn đa thuê bao (Multi-tenant onboarding): đăng ký sàn giao dịch, cung cấp vai trò và mời tài khoản môi giới qua email với token thiết lập có thời hạn.
- Kiểm soát truy cập dựa trên vai trò (RBAC) được thực thi tại mọi endpoint API với ma trận phân quyền đầy đủ bao gồm các thao tác về listing, khách hàng, người dùng, phân tích và quản lý hệ thống.
- Tập hợp số liệu thống kê hàng ngày cho khối lượng tìm kiếm, số lượng tin nhắn, việc sử dụng token LLM và hoạt động của môi giới; hiển thị dưới dạng biểu đồ trực quan cho Quản trị viên Sàn.
- Nhật ký kiểm toán (Audit log) đầy đủ ghi lại sự khác biệt (diffs) trước/sau đối với tất cả các thao tác CRUD nhạy cảm.
- Endpoint kiểm tra tình trạng hệ thống giám sát kết nối tới PostgreSQL, Qdrant, Mem0 và nhà cung cấp LLM.

**Lợi ích (Benefits):**

Việc triển khai ReaPilot mang lại những lợi thế đáng kể, có thể đo lường được cho các tổ chức bất động sản:

- **Hiệu quả (Efficiency):** Giảm mạnh thời gian tìm kiếm bất động sản từ việc lọc thủ công mất nhiều phút xuống dưới 3 giây cho các truy vấn bằng ngôn ngữ tự nhiên, đồng thời loại bỏ việc soạn thảo tư vấn lặp đi lặp lại bằng cách cung cấp lời khuyên nhận biết ngữ cảnh do AI tạo ra.
- **Tính thông minh (Intelligence):** Cải thiện chất lượng khớp nối khách hàng thông qua tìm kiếm ngữ nghĩa chính xác và liên tục cải thiện qua việc giữ lại bộ nhớ dài hạn — hệ thống trở nên thông minh hơn về từng khách hàng với mỗi lần tương tác.
- **Tiết kiệm chi phí (Cost-Effectiveness):** Giảm chi phí vận hành từ các công cụ phân mảnh (Excel, nhóm trò chuyện, ghi chú giấy) bằng cách hợp nhất tất cả quy trình làm việc của môi giới vào một nền tảng duy nhất, thống nhất với việc quản lý hạn ngạch token LLM được kiểm soát.
- **Khả năng mở rộng (Scalability):** Kiến trúc đa thuê bao với sự cách ly dữ liệu `tenant_id` nghiêm ngặt cho phép nền tảng onboard đồng thời nhiều công ty bất động sản mà không bị rò rỉ chéo, và thiết kế API không trạng thái (stateless) hỗ trợ khả năng mở rộng ngang (horizontal scaling) khi tải lượng người dùng tăng lên.
- **Bảo mật & Tin cậy (Security & Trust):** RBAC toàn diện, JWT với tính năng xoay vòng refresh token, băm mật khẩu bcrypt và nhật ký kiểm toán không thể thay đổi đảm bảo cả tính bảo mật dữ liệu và trách nhiệm giải trình quy định cho mọi hoạt động của tenant.

## 3. Yêu Cầu Người Dùng (User Requirements)

Phần này mô tả **mục tiêu, nhiệm vụ và kỳ vọng** của từng nhóm người dùng theo mô hình phân vai đã xác định. Yêu cầu được trình bày theo dạng câu chuyện người dùng (User Story) cấp cao.

### 3.1. Broker (Nhà Môi Giới)

Broker là **người dùng chính và quan trọng nhất** của hệ thống, sử dụng ReaPilot hàng ngày trong công việc tư vấn khách hàng và quản lý danh mục bất động sản.

#### 3.1.1. Mục tiêu nghiệp vụ

| # | Mục tiêu | Mô tả |
|---|---|---|
| B-G1 | Tìm kiếm nhanh | Tìm được listing phù hợp nhu cầu khách trong < 30 giây |
| B-G2 | Hiểu khách hàng sâu | Hệ thống tự nhớ sở thích dài hạn, không cần nhắc lại |
| B-G3 | Tư vấn chính xác hơn | AI gợi ý listing phù hợp trong khi chat với khách |
| B-G4 | Tiết kiệm thời gian soạn thảo | AI tự sinh nội dung tư vấn theo ngữ cảnh |
| B-G5 | Định giá nhanh | Biết ngay căn nhà có đang được giá thị trường hay không |

#### 3.1.2. Các câu chuyện người dùng (User Stories)

**Nhóm UR-B1: Tìm kiếm Listing bằng ngôn ngữ tự nhiên**

| ID | User Story | Tiêu chí chấp nhận |
|---|---|---|
| UR-B1.1 | Là Broker, tôi muốn gõ câu tìm kiếm bằng tiếng Việt tự nhiên như _"tìm nhà 3 phòng ngủ dưới 3 tỷ ở Thủ Đức"_ để hệ thống tự hiểu và trả về kết quả phù hợp, **không cần chọn từng bộ lọc thủ công**. | Hệ thống phân tích câu truy vấn, trích xuất điều kiện `giá <= 3 tỷ`, `khu vực = Thủ Đức`, `số phòng ngủ = 3` và trả về danh sách listing khớp trong vòng 3 giây. |
| UR-B1.2 | Là Broker, tôi muốn xem kết quả tìm kiếm kết hợp từ cả lọc thuộc tính cứng lẫn tìm kiếm ngữ nghĩa để không bỏ sót listing phù hợp về ý nghĩa dù không khớp từ khóa chính xác. | Kết quả hiển thị danh sách đã gộp từ truy vấn SQL (PostgreSQL) và tìm kiếm vector (Qdrant), được loại trùng và sắp xếp theo độ phù hợp. |
| UR-B1.3 | Là Broker, tôi muốn xem nhãn định giá (Rẻ / Hợp lý / Đắt) ngay trên thẻ kết quả tìm kiếm để có thể nhanh chóng lọc căn hàng tốt khi tư vấn khách. | Mỗi listing trong kết quả tìm kiếm hiển thị badge nhận định giá được tính từ đơn giá m² so sánh với mức trung bình khu vực. |

**Nhóm UR-B2: Quản lý Khách hàng**

| ID | User Story | Tiêu chí chấp nhận |
|---|---|---|
| UR-B2.1 | Là Broker, tôi muốn tạo và cập nhật hồ sơ khách hàng với đầy đủ thông tin liên hệ, ngân sách, khu vực mong muốn và trạng thái chăm sóc để dễ theo dõi toàn bộ pipeline khách hàng. | Form tạo/chỉnh sửa Client lưu được đầy đủ: tên, SĐT, email, `budget_min/max`, `preference_json`, `status` (new → contacted → qualified → negotiating → closed → cancelled). |
| UR-B2.2 | Là Broker, tôi muốn xem nhật ký các listing đã gửi cho từng khách hàng và trạng thái phản hồi của họ để không bỏ lỡ bước follow-up. | Tab Timeline của Client hiển thị danh sách `ClientListing` với thông tin listing đã gửi, ngày gửi và trạng thái (sent / viewed / interested / rejected). |
| UR-B2.3 | Là Broker, tôi muốn tìm kiếm và lọc danh sách khách hàng theo tên, trạng thái và khu vực quan tâm để quản lý danh sách lớn hiệu quả. | Giao diện CRM có thanh tìm kiếm theo tên/SĐT và bộ lọc theo `status`, `goal_type`, `budget` với phân trang. |

**Nhóm UR-B3: Chat AI Copilot có ngữ cảnh**

| ID | User Story | Tiêu chí chấp nhận |
|---|---|---|
| UR-B3.1 | Là Broker, tôi muốn chat với AI Copilot và gắn kèm hồ sơ một khách hàng vào phiên chat để AI tự động tham chiếu thông tin khách khi đưa ra gợi ý. | Chat session được liên kết với `client_id`, AI nhận được `preference_json` và lịch sử tương tác của khách để đưa ra phản hồi phù hợp. |
| UR-B3.2 | Là Broker, tôi muốn AI tự động gợi ý các listing phù hợp nhất trong giỏ hàng khi đang chat về nhu cầu của khách. | Khi đang chat, AI tự động gợi ý các Listing phù hợp nhất trong giỏ hàng dựa trên phân tích nhu cầu và sở thích của khách hàng mà không cần Broker tìm kiếm thủ công. |

## 4. Yêu Cầu Chức Năng (Functional Requirements)

### 4.1. FE-01: Xác Thực & Quản Trị Hệ Thống (Auth & RBAC)

#### 4.1.1. Xác thực người dùng (Authentication)

**FR-01-01: Đăng ký tài khoản mới (POST /auth/register)**
- Mô tả: Cho phép người dùng đăng ký một tài khoản cá nhân mới trên hệ thống (chưa liên kết với bất kỳ sàn giao dịch/tenant nào).
- Actor: Khách vãng lai / Người dùng mới.
- Luồng xử lý chính: Client gửi thông tin đăng ký (email, password, full_name). Router chuyển tiếp sang `AuthService.register()`, thực hiện băm mật khẩu bằng `bcrypt` và lưu bản ghi vào bảng `users` với vai trò mặc định là trống (`role_id = null`).

**FR-01-02: Đăng nhập hệ thống (POST /auth/login)**
- Mô tả: Xác thực người dùng bằng email và mật khẩu. Sau khi đăng nhập thành công, hệ thống cấp Access Token và lưu Refresh Token trong Cookie.
- Actor: Môi giới (Broker), Admin Sàn (Tenant Admin), Super Admin.
- Luồng xử lý chính: Client gửi email và mật khẩu. `AuthService.login()` kiểm tra thông tin đăng nhập trong database, truy xuất vai trò và danh sách quyền hạn đi kèm. Hệ thống sinh Access Token (JWT ngắn hạn) trả về trong response, đồng thời sinh Refresh Token (dài hạn) được băm lưu trong bảng `user_sessions` và ghi vào HTTP-Only Cookie `refresh_token` trên trình duyệt của client.

**FR-01-03: Làm mới Access Token (POST /auth/refresh)**
- Mô tả: Cấp Access Token mới khi token cũ hết hạn bằng cách sử dụng Refresh Token được truyền từ Cookie của Client.
- Actor: Hệ thống (Client-side tự động gọi).
- Luồng xử lý chính: Client gửi yêu cầu làm mới mà không cần Bearer token, trình duyệt tự động đính kèm Cookie `refresh_token`. `AuthService.refresh()` kiểm tra tính hợp lệ và thời hạn của token trong bảng `user_sessions`, thu hồi token cũ (ghi `revoked_at`), sinh cặp Access/Refresh Token mới, cập nhật Cookie trên Client và trả Access Token mới về trong response.

**FR-01-04: Đăng xuất (POST /auth/logout)**
- Mô tả: Đăng xuất tài khoản, thu hồi session hiện tại và xóa cookie trên client.
- Actor: Tất cả người dùng đã xác thực.
- Luồng xử lý chính: Client gửi yêu cầu kèm Cookie `refresh_token`. `AuthService.logout()` thu hồi session tương ứng trong database (ghi `revoked_at` trong `user_sessions`) và xóa Cookie `refresh_token` trên trình duyệt.

**FR-01-05: Đổi mật khẩu cá nhân (POST /auth/me/change-password)**
- Mô tả: Cho phép bất kỳ người dùng nào đang đăng nhập tự đổi mật khẩu của chính mình. Sau khi đổi thành công, thu hồi tất cả các phiên đăng nhập khác của người dùng đó.
- Actor: Tất cả người dùng đã xác thực.
- Luồng xử lý chính: Client gửi mật khẩu hiện tại (`current_password`) và mật khẩu mới (`new_password`). `AuthService.change_password()` kiểm tra mật khẩu hiện tại. Nếu đúng, hệ thống băm mật khẩu mới bằng `bcrypt` và cập nhật vào DB, đồng thời thu hồi tất cả các session đang hoạt động của người dùng đó (set `revoked_at = now()`, buộc đăng nhập lại trên các thiết bị khác).

**FR-01-06: Khôi phục mật khẩu (POST /auth/forgot-password, POST /auth/reset-password)**
- Mô tả: Hỗ trợ người dùng khôi phục tài khoản qua email khi quên mật khẩu.
- Actor: Khách vãng lai / Người dùng quên mật khẩu.
- Luồng xử lý chính:
  1. Yêu cầu reset (Forgot): Người dùng nhập email. `AuthService.forgot_password()` sinh mã token khôi phục có thời hạn lưu vào bảng `password_resets`, sau đó gửi email chứa link reset password kèm token qua dịch vụ SMTP.
  2. Đặt lại mật khẩu (Reset): Người dùng truy cập link, nhập token và mật khẩu mới. `AuthService.reset_password()` kiểm tra tính hợp lệ và thời hạn của token. Nếu hợp lệ, hệ thống cập nhật mật khẩu mới và hủy hiệu lực của token.

#### 4.1.2. Cơ chế bảo mật và cách ly

**FR-01-07: Cách ly dữ liệu đa thuê (Multi-tenancy Isolation)**
- Mô tả: Cơ chế ngầm đảm bảo tính an toàn dữ liệu, tuyệt đối không rò rỉ thông tin giữa các sàn giao dịch (Tenant).
- Actor: Hệ thống.
- Luồng xử lý chính: Khi người dùng đăng nhập, thông tin `tenant_id` được mã hóa vào Access Token. Mọi API nghiệp vụ nhạy cảm đều có dependency để trích xuất `tenant_id` từ token. Tầng Service và Repository bắt buộc áp dụng điều kiện lọc `tenant_id` trong mọi truy vấn SQL và Vector search.
- Thiết lập Tenant: Để onboard một sàn giao dịch (Tenant) mới, thông tin Tenant được cấu hình trực tiếp trong database hoặc seed dữ liệu mẫu, chưa có API đăng ký công khai.

**FR-01-08: Phân quyền theo vai trò (RBAC Guard)**
- Mô tả: Kiểm soát truy cập của người dùng đối với các tài nguyên nghiệp vụ thông qua ma trận vai trò và quyền hạn.
- Actor: Hệ thống.
- Luồng xử lý chính: Middleware `permission_guard(resource, action)` kiểm tra vai trò của người dùng hiện tại có liên kết với quyền tương ứng trong bảng `role_permissions` hay không trước khi cho phép Router chuyển tiếp yêu cầu xử lý.
- Ma trận phân quyền thực tế:
  - Broker: Đọc/Tạo/Sửa/Xóa Listings (sửa/xóa chỉ áp dụng cho BĐS mình tạo); Đọc/Tạo/Sửa/Xóa Clients (chỉ khách của mình); Tìm kiếm BĐS; Chat AI.
  - Tenant Admin: Toàn quyền quản trị Listings, Clients, Users và xem Roles trong phạm vi Tenant.
  - Super Admin: Toàn quyền trên toàn hệ thống (vượt biên giới Tenant).

---

### 4.2. FE-02: Quản Lý Thành Viên Sàn (User Management)

**FR-02-01: Liệt kê thành viên (GET /users)**
- Mô tả: Xem danh sách toàn bộ người dùng thuộc sàn giao dịch (Tenant) hiện tại.
- Actor: Tenant Admin, Super Admin.
- Luồng xử lý chính: Hệ thống lọc danh sách người dùng theo `tenant_id` lấy từ context đăng nhập, hỗ trợ phân trang (`limit`, `offset`) và trả về danh sách user công khai.

**FR-02-02: Tạo thành viên mới (POST /users)**
- Mô tả: Admin tạo tài khoản thủ công cho nhân viên môi giới (Broker) mới trong sàn.
- Actor: Tenant Admin, Super Admin.
- Luồng xử lý chính: Admin gửi email, full_name, password, role_id mong muốn. `UserService.create_user()` kiểm tra email chưa tồn tại trong Tenant, sau đó băm mật khẩu và tạo bản ghi user mới gắn với `tenant_id` của sàn.

**FR-02-03: Nhập thành viên hàng loạt từ Excel (POST /users/import-excel)**
- Mô tả: Hỗ trợ Admin tải lên file Excel (.xlsx) chứa danh sách nhân viên để khởi tạo hàng loạt tài khoản môi giới cùng lúc.
- Actor: Tenant Admin, Super Admin.
- Luồng xử lý chính: Admin tải lên file Excel. Hệ thống lưu tạm file, đọc từng hàng thông tin, validate cấu trúc, thực hiện tạo hàng loạt user trong DB và trả về báo cáo số lượng thành công, thất bại cho Admin.

**FR-02-04: Quản lý thông tin chi tiết thành viên (GET /users/{id}, PATCH /users/{id}, DELETE /users/{id})**
- Mô tả: Xem thông tin chi tiết, chỉnh sửa thông tin (email, tên, trạng thái hoạt động, vai trò) và xóa mềm (soft-delete bằng cách cập nhật trường `deleted_at`) đối với thành viên thuộc sàn.
- Actor: Tenant Admin, Super Admin.
- Luồng xử lý chính: Hệ thống thực hiện các thao tác CRUD bản ghi trong DB PostgreSQL, kiểm tra quyền hạn `user:read/update/delete` và cô lập theo `tenant_id`.

---

### 4.3. FE-03: Xem Vai Trò & Quyền Hạn (Roles & Permissions)

**FR-03-01: Liệt kê vai trò trong sàn (GET /roles)**
- Mô tả: Xem danh sách các vai trò (Roles) được cấu hình cho sàn giao dịch hiện tại.
- Actor: Tenant Admin, Super Admin.
- Luồng xử lý chính: Hệ thống truy vấn bảng `roles` lọc theo `tenant_id` của người dùng, sắp xếp các vai trò hệ thống lên trước.

**FR-03-02: Xem quyền hạn cá nhân (GET /roles/me)**
- Mô tả: Lấy chi tiết thông tin tài khoản, vai trò hiện tại và danh sách các quyền hạn nghiệp vụ cụ thể của chính người dùng đang đăng nhập.
- Actor: Môi giới (Broker), Tenant Admin, Super Admin.
- Luồng xử lý chính: Hệ thống nạp thông tin user và truy vấn bảng `role_permissions` liên kết với `role_id` của user để trả về danh sách các permission code cụ thể (ví dụ: `listing:read`, `client:create`,...).

**FR-03-03: Xem quyền hạn của thành viên khác (GET /roles/users/{user_id})**
- Mô tả: Xem vai trò và danh sách quyền hạn chi tiết của một người dùng bất kỳ thuộc sàn.
- Actor: Tenant Admin, Super Admin.
- Luồng xử lý chính: Hệ thống kiểm tra người gọi có phải là admin của sàn không, nạp thông tin user mục tiêu và truy vấn DB trả về context quyền hạn tương tự như `/roles/me`.

**FR-03-04: Xem chi tiết vai trò theo ID (GET /roles/{role_id})**
- Mô tả: Lấy chi tiết thông tin vai trò cụ thể qua ID của vai trò.
- Actor: Tenant Admin, Super Admin.
- Luồng xử lý chính: Hệ thống kiểm tra quyền hạn `role:read`, truy vấn bảng `roles` và trả về thông tin chi tiết vai trò.

---

### 4.4. FE-04: Quản Lý Bất Động Sản (Listing Management)

**FR-04-01: Nghiệp vụ CRUD Bất động sản (POST /listings, GET /listings, GET /listings/{id}, PATCH /listings/{id}, DELETE /listings/{id})**
- Mô tả: Quản lý danh mục bất động sản trong giỏ hàng của sàn. Môi giới (Broker) chỉ có quyền sửa/xóa các BĐS do chính mình tạo (Ownership check), Admin có quyền quản trị toàn bộ giỏ hàng của Tenant. Thao tác xóa BĐS là xóa mềm (`deleted_at`).
- Actor: Môi giới, Tenant Admin, Super Admin.
- Luồng xử lý chính:
  1. *Tạo (POST)*: Ghi nhận thông tin BĐS (tiêu đề, mô tả, diện tích, giá, địa chỉ, hình ảnh, thuộc tính mở rộng) vào bảng `listings`. Sau khi commit thành công, kích hoạt background task tạo vector embedding từ văn bản BĐS và upsert vào collection `listings_semantic` trên Qdrant. Đồng thời ghi nhận vào nhật ký kiểm toán (Audit Log).
  2. *Xem (GET)*: Hỗ trợ lọc theo trạng thái (`status`), khoảng giá (`min/max_price`), khoảng diện tích (`min/max_area`), loại BĐS, phân trang và sắp xếp.
  3. *Sửa (PATCH)*: Cập nhật từng trường thông tin được gửi lên, cập nhật lại chỉ mục vector trên Qdrant và ghi Audit Log.
  4. *Xóa (DELETE)*: Cập nhật `deleted_at = now()` cho bản ghi trong DB.

**FR-04-02: Cập nhật trạng thái Bất động sản (PATCH /listings/{id}/status)**
- Mô tả: Cập nhật nhanh trạng thái hoạt động của BĐS trong giỏ hàng (draft, active, inactive, sold, rented).
- Actor: Môi giới (chỉ BĐS của mình), Tenant Admin, Super Admin.
- Luồng xử lý chính: Nhận trạng thái mới từ payload, kiểm tra quyền sở hữu đối với Broker, cập nhật trường `status` trong database và đồng bộ trạng thái mới sang Qdrant vector database.

**FR-04-03: Nhập hàng loạt Bất động sản từ Excel (POST /listings/import-excel)**
- Mô tả: Tải lên file Excel (.xlsx) chứa hàng trăm/hàng nghìn BĐS để nhập nhanh vào giỏ hàng hệ thống.
- Actor: Môi giới, Tenant Admin.
- Luồng xử lý chính:
  1. Nhận file Excel, tạo bản ghi `ImportJob` với trạng thái "running".
  2. Hệ thống lưu file tạm, đọc dữ liệu các dòng, chuẩn hóa từng hàng sang schema chuẩn của hệ thống.
  3. Duyệt qua từng bản ghi: Nếu BĐS đã tồn tại (khớp `source_ref` và `source_type`) và tham số `replace_existing` là true thì thực hiện cập nhật; ngược lại tạo mới.
  4. Cập nhật kết quả thành công/thất bại vào bản ghi `ImportJob`.
  5. Đồng bộ hàng loạt (batch 50 records) các BĐS mới tạo/cập nhật sang Qdrant dưới dạng vector.

**FR-04-04: Nhập hàng loạt Bất động sản từ JSON (POST /listings/import-json)**
- Mô tả: Nhập dữ liệu giỏ hàng lớn từ payload JSON (dùng khi đồng bộ từ hệ thống thu thập thông tin crawl ngoài).
- Actor: Môi giới, Tenant Admin.
- Luồng xử lý chính: Tương tự như import Excel, hệ thống parse danh sách JSON, chuẩn hóa dữ liệu, ghi nhận Import Job và đồng bộ vector sang Qdrant.

**FR-04-05: Giám sát công việc Import (GET /listings/import-jobs, GET /listings/import-jobs/{job_id})**
- Mô tả: Xem danh sách lịch sử và chi tiết tiến độ của từng công việc import hàng loạt trong Tenant.
- Actor: Môi giới, Tenant Admin.
- Luồng xử lý chính: Hệ thống truy vấn bảng `import_jobs` trong database lọc theo `tenant_id`, trả về thông tin trạng thái công việc (pending, running, completed, failed) và số lượng bản ghi xử lý thành công.

---

### 4.5. FE-05: Quản Lý Khách Hàng (Client CRM)

**FR-05-01: CRUD Hồ sơ khách hàng (POST /clients, GET /clients, GET /clients/{id}, PATCH /clients/{id}, DELETE /clients/{id})**
- Mô tả: Quản lý thông tin liên hệ, ngân sách mong muốn, sở thích (`preference_json`) và trạng thái giao dịch (Mới -> Đã liên hệ -> Có tiềm năng -> Thương lượng -> Đã chốt/Hủy) của khách hàng. Broker chỉ xem/sửa khách hàng do mình quản lý. Xóa khách hàng là xóa mềm.
- Actor: Môi giới, Tenant Admin.
- Luồng xử lý chính: Thực hiện CRUD thông tin trên bảng `clients` trong PostgreSQL. Hệ thống ghi nhật ký kiểm toán chạy ngầm (Audit Log) cho mỗi lần thay đổi hồ sơ khách hàng.

**FR-05-02: Ghi nhận và quản lý Bất động sản đã gửi cho khách (POST/GET/DELETE /clients/{client_id}/listings, GET /clients/{client_id}/listings/{listing_id})**
- Mô tả: Liên kết các BĐS cụ thể từ giỏ hàng đã giới thiệu cho khách hàng, hỗ trợ theo dõi phản hồi của khách hàng (sent, viewed, interested, rejected).
- Actor: Môi giới, Tenant Admin.
- Luồng xử lý chính: Khi Broker giới thiệu BĐS cho khách hàng, hệ thống lưu bản ghi vào bảng `client_listings` để ghi lại lịch sử gửi tin. Broker có thể xem danh sách đã gửi, kiểm tra xem BĐS này đã gửi cho khách hàng này chưa, hoặc gỡ liên kết khi cần.

**FR-05-03: Xem dòng thời gian tương tác (GET /clients/{client_id}/timeline)**
- Mô tả: Xem toàn bộ các sự kiện lịch sử tương tác với khách hàng bao gồm cuộc gọi, ghi chú chăm sóc, tin nhắn và các listing đã gửi theo trình tự thời gian.
- Actor: Môi giới, Tenant Admin.
- Luồng xử lý chính: Hệ thống truy vấn dòng thời gian từ bảng `client_listings` (các tin đã gửi) kết hợp với các tương tác thủ công được ghi lại để hiển thị dạng Timeline trực quan.

**FR-05-04: Ghi nhận tương tác mới (POST /clients/{client_id}/interactions)**
- Mô tả: Broker tự ghi nhận các ghi chú chăm sóc khách hàng sau mỗi cuộc gọi, buổi hẹn xem nhà hoặc trao đổi tin nhắn.
- Actor: Môi giới.
- Luồng xử lý chính: Broker gửi loại tương tác (note, call, email, message) and nội dung. Hệ thống lưu trữ vào bảng dữ liệu tương tác để cập nhật hiển thị trên Timeline.

**FR-05-05: Lấy hồ sơ ngữ cảnh khách hàng (GET /clients/{client_id}/context)**
- Mô tả: Hệ thống tự động thu thập thông tin thu gọn về nhu cầu, sở thích và danh sách các BĐS gửi gần đây của khách hàng để phục vụ việc nạp ngữ cảnh vào Trợ lý AI.
- Actor: Hệ thống.
- Luồng xử lý chính: Hệ thống truy vấn thông tin khách hàng từ DB, tổng hợp `preference_json`, khoảng giá, vị trí quan tâm và danh sách IDs các listing đã gửi để cấu hình thành context schema phục vụ cho AI search và chat.

---

### 4.6. FE-06: Tìm Kiếm Lai AI (AI Hybrid Search)

**FR-06-01: Tìm kiếm Bất động sản tích hợp (POST /search)**
- Mô tả: Tìm kiếm BĐS trong giỏ hàng kết hợp giữa câu truy vấn tự do bằng tiếng Việt (`query_text`) và các bộ lọc thuộc tính có cấu trúc (khoảng giá, diện tích, vị trí, tiện ích...).
- Actor: Môi giới, Tenant Admin.
- Luồng xử lý chính:
  1. Client gửi yêu cầu chứa `query_text` và các trường bộ lọc thuộc tính cứng (`SearchFilters`).
  2. `SearchService` phân tách luồng tìm kiếm chạy song song bằng ThreadPool:
     - **Luồng 1 (SQL Lexical Filter)**: Truy vấn PostgreSQL lọc chính xác các thuộc tính cứng (loại BĐS, giá, diện tích, vị trí địa lý chi tiết, số phòng, số tầng...).
     - **Luồng 2 (Qdrant Semantic Search)**: Nếu `query_text` không rỗng, gọi `EmbeddingService` (dùng model FastEmbed chạy local) sinh vector biểu diễn của câu query. Truy vấn tương đồng cosine trên Qdrant collection `listings_semantic` (lọc theo `tenant_id`) để lấy các ID của BĐS khớp về mặt ngữ nghĩa (ví dụ: "yên tĩnh", "gần chợ", "view sông").
  3. Gộp kết quả: Đặt danh sách kết quả SQL (khớp cứng) lên đầu, tiếp theo là danh sách kết quả từ Qdrant (chưa xuất hiện trong danh sách SQL) gộp vào cuối để tránh trùng lặp.
  4. Ghi log truy vấn vào bảng `search_queries` và trả kết quả về Client.

**FR-06-02: Phản hồi kết quả tìm kiếm (POST /search/feedback)**
- Mô tả: Ghi nhận phản hồi của Broker đối với các kết quả tìm kiếm được trả về (nhấp chuột xem, lưu lại, bỏ qua, không phù hợp).
- Actor: Môi giới.
- Luồng xử lý chính: Hệ thống lưu hành vi phản hồi (feedback_type: clicked, skipped, booked, rejected) vào bảng `search_feedback` liên kết với `search_query_id` và `listing_id` để làm dữ liệu tối ưu thuật toán xếp hạng.

---

### 4.7. FE-07: Trợ Lý Chat AI Có Ngữ Cảnh (LangGraph Chat Copilot)

**FR-07-01: Quản lý phiên hội thoại AI (POST/GET/PATCH/DELETE /chat/sessions, POST /chat/sessions/{session_id}/reset-memory)**
- Mô tả: Khởi tạo và quản lý các phiên chat AI. Khi tạo phiên chat, Broker có thể tùy chọn liên kết với một khách hàng (`client_id`) để AI tự nạp ngữ cảnh hồ sơ. Reset memory để làm sạch lịch sử ngắn hạn của phiên.
- Actor: Môi giới.
- Luồng xử lý chính: Hệ thống thực hiện các thao tác CRUD trên bảng `chat_sessions`. Khi reset-memory, hệ thống xóa lịch sử hội thoại ngắn hạn được lưu trong DB của phiên chat đó để bắt đầu hội thoại mới.

**FR-07-02: Xem lịch sử tin nhắn (GET /chat/sessions/{session_id}/messages)**
- Mô tả: Tải lại lịch sử toàn bộ các lượt tin nhắn trao đổi giữa môi giới và AI trong phiên chat đó.
- Actor: Môi giới.
- Luồng xử lý chính: Hệ thống truy vấn bảng `chat_messages` lọc theo `session_id`, sắp xếp tăng dần theo thời gian tạo để trả về toàn bộ cuộc trò chuyện.

**FR-07-03: Điều phối hội thoại AI (POST /chat/messages/ai)**
- Mô tả: Cổng gọi AI Orchestrator. Broker gửi tin nhắn, hệ thống kích hoạt LangGraph Workflow điều phối để trả về phản hồi thông minh, có ngữ cảnh và gợi ý BĐS phù hợp.
- Actor: Môi giới.
- Luồng xử lý chính (LangGraph Workflow):
  1. **Node `load_session`**: Nạp lịch sử 10 tin nhắn gần nhất trong phiên, nạp hồ sơ khách hàng liên kết (nếu có), và gọi dịch vụ bộ nhớ dài hạn `Mem0Service` để nạp các thông tin (facts) đã lưu trữ từ trước.
  2. **Node `classify_intent`**: Sử dụng mô hình Google Gemini để phân loại ý định tin nhắn của người dùng thành 5 loại ý định:
     - `greeting`: Chào hỏi thông thường (ví dụ: "Xin chào", "Hi").
     - `search`: Yêu cầu tìm kiếm listing (ví dụ: "Tìm nhà 3 tỷ Thủ Đức").
     - `consult`: Tư vấn tổng hợp về khách (ví dụ: "Khách này nên xem căn nào?").
     - `client_info`: Hỏi thông tin khách hàng (ví dụ: "Khách này cần gì?", "Ngân sách là bao nhiêu?").
     - `price_check`: Hỏi, so sánh hoặc đánh giá giá (ví dụ: "Căn này có đắt không?").
  3. **Node `assemble_context`**: Tùy theo ý định vừa phân loại, hệ thống tự động chuẩn bị ngữ cảnh:
     - Nếu là `search` hoặc `price_check` -> Gọi `SearchService` để thực hiện Hybrid Search tìm kiếm các listing phù hợp nhu cầu của khách hàng.
     - Nếu là `client_info` hoặc `consult` -> Tổng hợp thông tin hồ sơ `Client` gắn với phiên chat.
  4. **Node `llm_with_context`**: Tạo prompt tích hợp đầy đủ: lịch sử chat, memories dài hạn, hồ sơ khách hàng, danh sách listing khớp. Gửi prompt đến Google Gemini để sinh phản hồi (hỗ trợ phản hồi dạng luồng - streaming).
     - *Đặc tả Định Giá Thông Minh (Price Intelligence)*: Khi ý định được phân loại là `price_check`, LLM sử dụng prompt chuyên biệt `chat_price_check` để phân tích đơn giá trên diện tích (`price / area`) của các listings trong kết quả tìm kiếm, so sánh giá giữa các BĐS cùng khu vực, và đưa ra nhận định hợp lý dưới dạng ngôn ngữ tự nhiên (ví dụ: rẻ hơn, hợp lý, hay đắt hơn mặt bằng chung của khu vực).
  5. **Node `build_trace`**: Lưu tin nhắn của Broker và tin nhắn phản hồi của AI vào bảng `chat_messages` kèm metadata. Kích hoạt background task chạy ngầm để:
     - Gọi `Mem0Service` trích xuất facts sở thích mới từ tin nhắn và cập nhật vào Qdrant.
     - Tự động tóm tắt hội thoại (sau mỗi 10 tin nhắn/5 lượt trao đổi) bằng LLM để nén ngữ cảnh, cập nhật trường `summary_text` của ChatSession nhằm giữ context window gọn nhẹ.

---

### 4.8. FE-08: Bộ Nhớ Dài Hạn AI (Mem0 Memory)

**FR-08-01: Tự động trích xuất sự thật (Fact Extraction)**
- Mô tả: Cơ chế chạy ngầm tự động nhận diện và trích xuất các sở thích dài hạn hoặc thông tin quan trọng của khách hàng được nhắc tới trong cuộc chat.
- Actor: Hệ thống (Background task).
- Luồng xử lý chính: Ngay sau khi có tin nhắn mới, hệ thống kích hoạt background task, `Mem0Service` gửi nội dung tin nhắn đến LLM để trích xuất các facts dạng văn bản ngắn (ví dụ: "khách thích nhà hướng Đông", "không thích ngõ hẻm"). Hệ thống chuyển đổi các facts thành vector embedding và lưu trữ vào Qdrant với khóa phạm vi `session_{id}_client_{id}`.

**FR-08-02: Xem danh sách bộ nhớ dài hạn của phiên (GET /chat/sessions/{session_id}/memories)**
- Mô tả: Xem danh sách các facts bộ nhớ dài hạn mà AI đã học được liên kết với phiên chat hiện tại.
- Actor: Môi giới.
- Luồng xử lý chính: Hệ thống gọi `Mem0Service.get_all(session_id, client_id)` để truy vấn toàn bộ facts đang được lưu trữ trên Qdrant vector database thuộc phạm vi phiên chat.

**FR-08-03: Xóa bỏ bộ nhớ dài hạn (DELETE /chat/memories/{memory_id})**
- Mô tả: Cho phép Broker xóa các facts bộ nhớ dài hạn bị AI trích xuất nhầm lẫn hoặc đã lỗi thời, nhằm đảm bảo AI không đưa ra các tư vấn sai lệch sau này.
- Actor: Môi giới.
- Luồng xử lý chính: Broker thực hiện yêu cầu xóa kèm `memory_id`. Hệ thống gọi `Mem0Service.delete_memory(memory_id)` để xóa vector point tương ứng trên Qdrant.

---

### 4.9. FE-09: Tiện Ích Vận Hành & Giám Sát (System Utilities)

**FR-09-01: Kiểm tra trạng thái hệ thống (GET /health)**
- Mô tả: Endpoint công khai kiểm tra khả năng kết nối và độ trễ tới các thành phần phụ thuộc chính để đảm bảo hệ thống vận hành trơn tru.
- Actor: Hệ thống / Quản trị viên (Không yêu cầu xác thực).
- Luồng xử lý chính: Thực hiện truy vấn kiểm tra PostgreSQL (SELECT 1), kiểm tra kết nối Qdrant client (`get_collections`) và kiểm tra các cấu hình biến môi trường bắt buộc (.env). Trả về HTTP 200 (nếu ok/degraded) hoặc HTTP 503 (nếu lỗi postgres/cấu hình bắt buộc).

**FR-09-02: Ghi nhận nhật ký kiểm toán (Audit Log)**
- Mô tả: Cơ chế tự động ghi nhận lịch sử thay đổi thông tin đối với các thực thể nhạy cảm (Listing, Client) để phục vụ quản trị dữ liệu.
- Actor: Hệ thống (Chạy ngầm).
- Luồng xử lý chính: Khi thực hiện tạo, sửa, xóa listing hoặc client, Service tự động gọi `AuditDatabaseService.log_action()` ghi nhận sự khác biệt dữ liệu trước/sau (diffs) dưới dạng JSON vào bảng `audit_logs` trong DB PostgreSQL. Admin có thể xem toàn bộ audit logs thông qua giao diện "Live Audit logs" trên Streamlit UI.

---
## 5. Yêu Cầu Phi Chức Năng (Non-Functional Requirements)

### 5.1. Yêu cầu Hiệu năng (Performance Requirements)

| ID | Yêu cầu | Ngưỡng mục tiêu | Phương pháp đo |
|---|---|---|---|
| **NFR-P1** | Độ trễ API tìm kiếm lai (Hybrid Search) | ≤ 3 giây (P95) | Load test với 50 req concurrent |
| **NFR-P2** | Độ trễ phản hồi chat AI (non-streaming) | ≤ 5 giây (P95) | Đo từ lúc POST đến khi nhận response |
| **NFR-P3** | Độ trễ truy vấn danh sách Listing | ≤ 500ms (P95) | Query với pagination 50 records |
| **NFR-P4** | Thông lượng API tối thiểu | ≥ 100 req/phút đồng thời | Apache JMeter load test |
| **NFR-P5** | Thời gian đồng bộ Qdrant sau import | ≤ 30 giây cho 1000 listings | Đo thời gian từ import xong đến khi tìm kiếm được |
| **NFR-P6** | Top 5 kết quả tìm kiếm đúng ý định | ≥ 80% | Đánh giá thủ công trên 100 truy vấn mẫu |

**Cơ chế tối ưu hiệu năng được áp dụng:**
- Luồng SQL và Vector search chạy song song bằng `ThreadPoolExecutor(max_workers=2)`.
- Đồng bộ Qdrant theo batch 50 records để giảm overhead kết nối.
- Connection pooling PostgreSQL qua `psycopg[pool]`.
- Access Token JWT có thời hạn ngắn; Refresh Token có cơ chế rotation để giảm tải DB.

### 5.2. Yêu cầu Bảo mật (Security Requirements)

| ID | Yêu cầu | Mô tả chi tiết |
|---|---|---|
| **NFR-S1** | Xác thực JWT bắt buộc | Mọi API endpoint (trừ `/auth/login`, `/auth/refresh`, `/health`) đều yêu cầu Bearer Token hợp lệ trong header `Authorization`. |
| **NFR-S2** | Cách ly dữ liệu đa thuê tuyệt đối | Mọi truy vấn đều phải bao gồm điều kiện `tenant_id = current_user.tenant_id`. Vi phạm này được kiểm thử trong unit test riêng biệt (multi-tenancy isolation tests). |
| **NFR-S3** | Mã hóa mật khẩu | Mật khẩu người dùng được hash bằng `bcrypt` (cost factor ≥ 12) trước khi lưu vào cột `password_hash`. Không bao giờ lưu mật khẩu plain text. |
| **NFR-S4** | Bảo vệ Refresh Token | Refresh Token được lưu dưới dạng hash trong bảng `user_sessions`. Token gốc không được lưu trong DB. Refresh Token có thời hạn và bị thu hồi ngay sau khi sử dụng (token rotation). |
| **NFR-S5** | Kiểm soát phân quyền theo vai trò (RBAC) | Mọi endpoint nhạy cảm có middleware kiểm tra quyền dựa trên vai trò. Broker không thể truy cập dữ liệu của Broker khác, kể cả trong cùng Tenant. |
| **NFR-S6** | HTTPS bắt buộc | Toàn bộ giao tiếp giữa Frontend và Backend phải qua HTTPS/TLS trong môi trường production. |
| **NFR-S7** | CORS kiểm soát chặt | Cấu hình `CORSMiddleware` với danh sách `allowed_origins` rõ ràng; không dùng wildcard `*` trong production. |
| **NFR-S8** | API Key bảo vệ tài nguyên AI | Gemini API Key và Qdrant API Key được lưu trong biến môi trường (`.env`), không được commit vào source control. |
| **NFR-S9** | Audit Trail đầy đủ | Mọi thao tác CRUD nhạy cảm đều được ghi vào `audit_logs` với thông tin actor, thời gian và nội dung thay đổi. |
| **NFR-S10** | Validation đầu vào | Mọi đầu vào từ người dùng đều được validate bởi Pydantic schema trước khi vào tầng Service. Giá trị không hợp lệ trả về lỗi 422 Unprocessable Entity rõ ràng. |

### 5.3. Yêu cầu Độ tin cậy (Reliability Requirements)

| ID | Yêu cầu | Ngưỡng |
|---|---|---|
| **NFR-R1** | Tính sẵn sàng hệ thống (Uptime) | ≥ 99% trong giờ hành chính (7:00–22:00) |
| **NFR-R2** | Độ bền dữ liệu (Data Durability) | Không mất dữ liệu listing và khách hàng ngay cả khi một component bị lỗi |
| **NFR-R3** | Xử lý lỗi AI graceful | Khi Gemini API lỗi/timeout, hệ thống trả về thông báo lỗi rõ ràng; không crash toàn ứng dụng |
| **NFR-R4** | Đồng bộ Qdrant best-effort | Khi Qdrant không khả dụng, listing vẫn tạo thành công; lỗi đồng bộ chỉ ghi cảnh báo, không block nghiệp vụ chính |

### 5.4. Yêu cầu Khả năng bảo trì (Maintainability Requirements)

| ID | Yêu cầu | Mô tả |
|---|---|---|
| **NFR-M1** | Structured Logging | Mọi thao tác quan trọng đều có log theo format chuẩn: `[Module] Action description (params)` với thời gian xử lý tính bằng giây. |
| **NFR-M2** | Database Migration | Quản lý schema bằng Alembic; mọi thay đổi cấu trúc DB phải có migration script riêng, có thể rollback. |
| **NFR-M3** | Kiểm thử tự động | Unit test coverage Backend ≥ 80% logic nghiệp vụ cốt lõi (pytest). Bao gồm test cases cho multi-tenancy isolation. |
| **NFR-M4** | Phân tầng rõ ràng | Kiến trúc phân tầng: `Router → Service → Repository → DB`. Không có business logic trong Router; không có raw SQL trong Service. |
| **NFR-M5** | API Documentation | Tự động sinh OpenAPI (Swagger) documentation từ FastAPI schema, luôn đồng bộ với code thực tế. |

### 5.5. Yêu cầu Khả năng mở rộng (Scalability Requirements)

| ID | Yêu cầu | Mô tả |
|---|---|---|
| **NFR-SC1** | Hỗ trợ nhiều Tenant | Hệ thống phải hỗ trợ ≥ 10 Tenant đồng thời hoạt động mà không ảnh hưởng chéo nhau. |
| **NFR-SC2** | Dữ liệu Listing lớn | Hệ thống phải xử lý được ≥ 100,000 listing trên một Tenant mà vẫn đảm bảo thời gian tìm kiếm ≤ 3 giây. |
| **NFR-SC3** | Horizontal Scaling Ready | Backend API được thiết kế stateless (trạng thái session qua JWT, không qua server memory), sẵn sàng cho horizontal scaling. |

### 5.6. Yêu cầu Khả năng sử dụng (Usability Requirements)

| ID | Yêu cầu | Mô tả |
|---|---|---|
| **NFR-U1** | Responsive Web Design | Giao diện hiển thị đúng trên màn hình desktop (≥1024px) và tablet (768-1023px). |
| **NFR-U2** | Thông báo lỗi rõ ràng | Mọi lỗi từ API phải có message mô tả nguyên nhân, không phải lỗi kỹ thuật thô. |
| **NFR-U3** | Phản hồi trực quan | Các thao tác mất thời gian (import Excel, tìm kiếm AI) phải có loading indicator. |

---

## 6. Các Yêu Cầu Khác (Other Requirements)

### 6.1. Yêu cầu về Dữ liệu (Data Requirements)

**DR-01: Mô hình dữ liệu quan hệ (Relational Data Model)**

Hệ thống sử dụng PostgreSQL với 12 bảng chính:

| Tên bảng | Mô tả | Quan hệ chính |
|---|---|---|
| `tenants` | Sàn giao dịch BĐS | Gốc của toàn bộ tenant data |
| `roles` | Vai trò người dùng | FK → tenants |
| `users` | Tài khoản người dùng | FK → tenants, roles |
| `user_sessions` | Phiên đăng nhập JWT | FK → users, tenants |
| `permissions` | Định nghĩa quyền hệ thống | Độc lập |
| `role_permissions` | Gán quyền cho vai trò | FK → roles, permissions |
| `listings` | Bất động sản | FK → tenants, users |
| `import_jobs` | Lịch sử import listing | FK → tenants, users |
| `clients` | Hồ sơ khách hàng | FK → tenants, users (broker) |
| `client_listings` | Lịch sử gửi listing cho khách | FK → tenants, clients, listings |
| `chat_sessions` | Phiên hội thoại AI | FK → tenants, users, clients |
| `chat_messages` | Tin nhắn trong hội thoại | FK → chat_sessions, users |
| `daily_stats` | Thống kê hoạt động hàng ngày | FK → tenants |
| `sync_jobs` | Lịch sử đồng bộ Qdrant | FK → tenants |
| `audit_logs` | Nhật ký kiểm toán | FK → tenants, users |
| `search_queries` | Lịch sử truy vấn tìm kiếm | FK → tenants, users, clients |
| `search_feedback` | Phản hồi kết quả tìm kiếm | FK → search_queries, listings |
| `password_resets` | Token đặt lại mật khẩu | FK → users |

**DR-02: Dữ liệu Vector (Qdrant)**

- **Collection**: `listings_semantic`
- **Vector size**: Phụ thuộc model FastEmbed (thường 384 hoặc 768 dimensions)
- **Distance metric**: Cosine Similarity
- **Payload fields**: `listing_id` (int), `tenant_id` (int), `title` (str)
- **Lọc theo tenant**: Sử dụng `FieldCondition(key="tenant_id", match=MatchValue(value=tenant_id))` trong mọi truy vấn.

**DR-03: Dữ liệu Bộ nhớ Mem0**

- Memories được tổ chức theo `memory_scope_key = f"session_{session_id}_client_{client_id}"`.
- Mỗi memory là một fact dạng văn bản ngắn được embed và lưu trong Qdrant qua Mem0 service.

### 6.2. Yêu cầu về Giao diện Ngoại vi (External Interface Requirements)

**EI-01: Google Gemini API**

- Mục đích: LLM cho intent classification, chat response generation, fact extraction.
- Thư viện: `google-genai >= 1.74`, `langchain-google-genai >= 4.2`.
- Cấu hình: `LLM_MODEL` (tên model), `GOOGLE_API_KEY` (API key).
- Xử lý lỗi: Retry với exponential backoff; log cảnh báo và trả lỗi 503 khi vượt rate limit.

**EI-02: Qdrant Vector Database**

- Mục đích: Lưu trữ và tìm kiếm vector embedding cho listings và memories.
- Thư viện: `qdrant-client >= 1.17`.
- Cấu hình: `QDRANT_URL`, `QDRANT_API_KEY`.
- Collection tự động được tạo nếu chưa tồn tại khi có listing đầu tiên.

**EI-03: Mem0 AI Service**

- Mục đích: Quản lý bộ nhớ dài hạn AI theo phạm vi phiên chat/khách hàng.
- Thư viện: `mem0ai[nlp] >= 2.0`.
- Tích hợp với Qdrant như backend lưu trữ.

**EI-04: SMTP Email Service**

- Mục đích: Gửi email mời tài khoản, email đặt lại mật khẩu.
- Cấu hình: `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `EMAIL_FROM`.

**EI-05: FastEmbed / Sentence-Transformers**

- Mục đích: Tạo vector embedding từ văn bản listing và truy vấn tìm kiếm.
- Thư viện: `fastembed >= 0.8`, `sentence-transformers >= 5.4`.
- Model chạy local (không phụ thuộc API ngoài).

### 6.3. Yêu cầu về Tuân thủ và Pháp lý (Compliance Requirements)

| ID | Yêu cầu | Mô tả |
|---|---|---|
| **CR-01** | Không lưu mật khẩu plain text | Tuân thủ thực hành bảo mật tối thiểu: password phải được hash trước khi lưu DB. |
| **CR-02** | Minh bạch về sử dụng AI | Giao diện phải chỉ rõ đây là phản hồi do AI tạo ra, không phải ý kiến của con người. |
| **CR-03** | Quyền xóa dữ liệu | Tenant Admin có quyền xóa mềm toàn bộ dữ liệu listing và khách hàng của sàn mình. |
| **CR-04** | Không chia sẻ dữ liệu cross-tenant | Hệ thống cam kết cách ly hoàn toàn; không có API nào trả về dữ liệu của Tenant khác trong cùng một response. |

### 6.4. Yêu cầu về Triển khai và Vận hành (Deployment & Operations)

**DO-01: Docker Containerization**

- Toàn bộ ứng dụng được đóng gói bằng Docker Compose bao gồm: FastAPI backend, PostgreSQL, Qdrant.
- File `.env.example` cung cấp template cấu hình cho môi trường mới.

**DO-02: Database Migration**

- Sử dụng Alembic để quản lý migration schema.
- Lệnh `alembic upgrade head` phải được chạy khi deploy phiên bản mới.
- Mọi migration phải có script downgrade để rollback.

**DO-03: Tài liệu cài đặt**

- Hệ thống phải kèm theo tài liệu hướng dẫn cài đặt từ đầu bao gồm: yêu cầu phần cứng/phần mềm, các bước setup Docker, cấu hình biến môi trường, seed dữ liệu ban đầu.

**DO-04: Seed dữ liệu ban đầu**

- Script khởi tạo dữ liệu mẫu (`app/seeds/`) tạo sẵn: Super Admin account, các Permission chuẩn, Role mặc định.
- Mục đích: Giúp demo và onboarding Tenant mới nhanh chóng.

### 6.5. Ràng buộc kỹ thuật về AI (AI Technical Constraints)

**AI-01: Giới hạn context window**

- Lịch sử hội thoại inject vào LLM được giới hạn 5 lượt chat gần nhất để tránh vượt quá context window.
- Tóm tắt tự động được kích hoạt sau 10 tin nhắn để nén ngữ cảnh.
- Memories Mem0 được cắt ngắn bằng hàm `truncate_text()` nếu quá dài.

**AI-02: Prompt versioning**

- Các prompt template được quản lý bởi `PromptManager` với versioning (`prompt_version = "v1"`).
- Intent-to-prompt mapping được định nghĩa trong `_INTENT_PROMPT_MAP` trong `chat_graph.py`.
- Metadata prompt được ghi vào `chat_messages.meta_data` để phục vụ phân tích chất lượng.

**AI-03: Graceful degradation khi AI không khả dụng**

- Khi LLM provider trả lỗi, hệ thống phản hồi thông báo lỗi rõ ràng, không crash.
- Tìm kiếm thuần SQL (Lexical Search) vẫn hoạt động độc lập khi Qdrant không khả dụng.
- Các chức năng CRUD listing và CRM hoàn toàn không phụ thuộc AI.

---

*Tài liệu này được xây dựng dựa trên phân tích codebase hiện tại (FastAPI Backend + React Frontend) tại thời điểm 05/2026. Phiên bản tiếp theo sẽ được cập nhật sau mỗi Sprint hoàn thành.*

---

**Cuối tài liệu – End of Document**
