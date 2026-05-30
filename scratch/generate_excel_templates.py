import openpyxl
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.styles import Font, PatternFill

def create_user_template():
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "User Import"

    headers = ["Họ và tên", "Email", "Mật khẩu", "Số điện thoại", "Vai trò", "Trạng thái"]
    ws.append(headers)

    instructions = [
        "(Bắt buộc nhập)", 
        "(Bắt buộc, không trùng lặp)", 
        "(Bắt buộc, tối thiểu 8 ký tự)", 
        "(Tùy chọn, vd: 0987654321)", 
        "(Chọn từ danh sách)", 
        "(Chọn từ danh sách)"
    ]
    ws.append(instructions)

    sample_data_1 = ["Nguyễn Văn A", "nguyenvana@gmail.com", "123456", "0901234567", "Quản trị viên", "Hoạt động"]
    sample_data_2 = ["Trần Thị B", "tranthib@gmail.com", "123456", "", "Môi giới viên", "Hoạt động"]
    ws.append(sample_data_1)
    ws.append(sample_data_2)

    # Style headers and instructions
    header_fill = PatternFill(start_color="D9EAD3", end_color="D9EAD3", fill_type="solid")
    instruction_fill = PatternFill(start_color="FFF2CC", end_color="FFF2CC", fill_type="solid")
    header_font = Font(bold=True)
    instruction_font = Font(italic=True, color="666666")

    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
    for cell in ws[2]:
        cell.fill = instruction_fill
        cell.font = instruction_font

    # Set column widths
    ws.column_dimensions['A'].width = 25
    ws.column_dimensions['B'].width = 30
    ws.column_dimensions['C'].width = 20
    ws.column_dimensions['D'].width = 25
    ws.column_dimensions['E'].width = 20
    ws.column_dimensions['F'].width = 15

    # Data Validations (Apply from row 3 onwards)
    dv_role = DataValidation(type="list", formula1='"Quản trị viên,Môi giới viên"', allow_blank=True)
    ws.add_data_validation(dv_role)
    dv_role.add('E3:E1048576')

    dv_status = DataValidation(type="list", formula1='"Hoạt động,Khóa"', allow_blank=True)
    ws.add_data_validation(dv_status)
    dv_status.add('F3:F1048576')

    wb.save("reference/User_Import_Template.xlsx")
    print("Created reference/User_Import_Template.xlsx")

def create_property_template():
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Property Import"

    headers = [
        "Số thứ tự (STT)", "Giao dịch", "Loại BĐS", "Tiêu đề", "Mô tả", "Giá (VNĐ)", "Diện tích (m2)", "Trạng thái",
        "Tỉnh/Thành phố", "Quận/Huyện", "Phường/Xã", "Tên đường", "Số nhà",
        "Mặt tiền (m)", "Đường vào (m)", "Số phòng ngủ", "Số phòng tắm", "Số tầng",
        "Hướng nhà", "Hướng ban công", "Pháp lý", "Nội thất",
        "Tiện ích (Tags)", "Hình ảnh", "Thông số khác"
    ]
    ws.append(headers)

    instructions = [
        "(Tuỳ chọn)", "(Bắt buộc chọn)", "(Bắt buộc chọn)", "(Bắt buộc)", "(Tuỳ chọn)", "(Nhập số nguyên, vd: 5000000)", "(Nhập số)", "(Bắt buộc chọn)",
        "(Bắt buộc)", "(Bắt buộc)", "(Bắt buộc)", "(Tuỳ chọn)", "(Tuỳ chọn)",
        "(Tuỳ chọn, nhập số)", "(Tuỳ chọn, nhập số)", "(Tuỳ chọn, nhập số)", "(Tuỳ chọn, nhập số)", "(Tuỳ chọn, nhập số)",
        "(Tuỳ chọn chọn list)", "(Tuỳ chọn chọn list)", "(Tuỳ chọn chọn list)", "(Tuỳ chọn chọn list)",
        "(Cách nhau dấu phẩy)", "(Link ảnh cách nhau phẩy)", "(Vd: Nở hậu: Có, Thang máy: 2)"
    ]
    ws.append(instructions)

    sample_data_1 = [
        "1", "Bán", "Căn hộ", "Bán căn hộ cao cấp 2PN", "View sông, full nội thất xịn", 5000000000, 75.5, "Đang mở bán",
        "Hồ Chí Minh", "Quận 2", "Thảo Điền", "Nguyễn Văn Hưởng", "12A",
        "", "", 2, 2, "",
        "Đông Nam", "Tây Bắc", "Sổ đỏ/Sổ hồng", "Đầy đủ",
        "Hồ bơi, Gym, Gần siêu thị", "https://example.com/img1.jpg, https://example.com/img2.jpg", "Bảo vệ: 24/7"
    ]
    sample_data_2 = [
        "2", "Cho thuê", "Nhà riêng", "Cho thuê nhà nguyên căn mặt tiền kinh doanh", "Khu sầm uất, tiện kinh doanh", 25000000, 100, "Đang mở bán",
        "Hồ Chí Minh", "Quận 1", "Bến Nghé", "Lê Lợi", "45",
        5, 10, 3, 3, 3,
        "Đông", "", "Sổ đỏ/Sổ hồng", "Nhà trống",
        "Mặt phố, Kinh doanh, Vỉa hè rộng", "https://example.com/img3.jpg", "Nở hậu: 2m, Thang máy: 1"
    ]
    ws.append(sample_data_1)
    ws.append(sample_data_2)

    # Style headers and instructions
    header_fill = PatternFill(start_color="D9EAD3", end_color="D9EAD3", fill_type="solid")
    instruction_fill = PatternFill(start_color="FFF2CC", end_color="FFF2CC", fill_type="solid")
    header_font = Font(bold=True)
    instruction_font = Font(italic=True, color="666666")

    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
    for cell in ws[2]:
        cell.fill = instruction_fill
        cell.font = instruction_font

    # Set column widths
    for col in range(1, len(headers) + 1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(col)].width = 20
    ws.column_dimensions['D'].width = 40 # Title
    ws.column_dimensions['E'].width = 50 # Description
    ws.column_dimensions['X'].width = 50 # Images
    ws.column_dimensions['Y'].width = 40 # Thông số khác

    # Number format for Giá (VNĐ) (Column F = 6)
    for row in range(3, 1000):
        ws.cell(row=row, column=6).number_format = '#,##0'

    # Data Validations (Apply from row 3 onwards)
    dv_transaction = DataValidation(type="list", formula1='"Bán,Cho thuê"', allow_blank=True)
    ws.add_data_validation(dv_transaction)
    dv_transaction.add('B3:B1048576')

    dv_type = DataValidation(type="list", formula1='"Nhà riêng,Căn hộ,Đất nền,Biệt thự"', allow_blank=True)
    ws.add_data_validation(dv_type)
    dv_type.add('C3:C1048576')

    dv_status = DataValidation(type="list", formula1='"Đang mở bán,Ngưng giao dịch"', allow_blank=True)
    ws.add_data_validation(dv_status)
    dv_status.add('H3:H1048576')
    
    huong_list = '"Đông,Tây,Nam,Bắc,Đông Bắc,Đông Nam,Tây Bắc,Tây Nam"'
    dv_huong = DataValidation(type="list", formula1=huong_list, allow_blank=True)
    ws.add_data_validation(dv_huong)
    dv_huong.add('S3:S1048576') # Hướng nhà
    dv_huong.add('T3:T1048576') # Hướng ban công

    dv_phaply = DataValidation(type="list", formula1='"Sổ đỏ/Sổ hồng,Hợp đồng mua bán,Giấy tay,Đang chờ sổ"', allow_blank=True)
    ws.add_data_validation(dv_phaply)
    dv_phaply.add('U3:U1048576')

    dv_noithat = DataValidation(type="list", formula1='"Cơ bản,Đầy đủ,Bàn giao thô,Nhà trống"', allow_blank=True)
    ws.add_data_validation(dv_noithat)
    dv_noithat.add('V3:V1048576')

    wb.save("reference/Property_Import_Template.xlsx")
    print("Created reference/Property_Import_Template.xlsx")

if __name__ == "__main__":
    create_user_template()
    create_property_template()
