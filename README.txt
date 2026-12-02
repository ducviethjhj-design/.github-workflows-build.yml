ROK BOT - APP AUTO THU MỎ (Windows)
===================================

A) CÁCH LẤY FILE RoKBot.exe (qua GitHub, miễn phí, không cần cài Python)
 1. Tạo repository mới trên GitHub (nên chọn Private), ví dụ tên rok-bot.
 2. Upload các file: app.py, rokbot.py, requirements.txt, README.txt.
 3. Bấm Add file > Create new file. Ở ô tên gõ chính xác:
        .github/workflows/build.yml
    (gõ dấu / thì GitHub tự tạo thư mục). Mở file build.yml đi kèm, copy toàn bộ
    nội dung dán vào, rồi Commit.
 4. Vào tab Actions, đợi build chạy xong (khoảng 2-4 phút, dấu tick xanh).
    Nếu không tự chạy: Actions > Build Windows exe > Run workflow.
 5. Bấm vào lần chạy đó, kéo xuống mục Artifacts, tải RoKBot (file zip), giải nén
    được RoKBot.exe. Đã gói sẵn ADB bên trong.

B) DÙNG APP
 1. Mở giả lập RoK, bật ADB debugging, đặt độ phân giải 1280x720 (đừng đổi sau này).
 2. Đặt RoKBot.exe vào một thư mục riêng (app sẽ tự tạo thư mục "templates" cạnh nó).
 3. Mở RoKBot.exe. Mục "Kết nối giả lập": chọn thiết bị trong danh sách; nếu trống,
    nhập địa chỉ (BlueStacks/MuMu thường 127.0.0.1:5555) rồi bấm "Kết nối địa chỉ".
 4. Bấm "Cắt ảnh mẫu": đưa game tới từng màn hình, bấm "Chụp màn hình", kéo chuột
    bao sát nút, chọn tên trong danh sách, bấm "Lưu vùng đã chọn". Làm cho đủ
    các nút có dấu ✖ (bắt buộc: btn_search, btn_search_go, btn_gather, btn_march,
    và biểu tượng các mỏ anh muốn thu).
 5. Tick loại mỏ muốn thu, bấm "Bắt đầu". Dừng bằng nút "Dừng".

C) CHẠY BẰNG PYTHON (không cần exe)
    pip install -r requirements.txt
    python app.py

D) LƯU Ý
 - Game cập nhật đổi giao diện: cắt lại ảnh mẫu bị đổi.
 - Bấm nhầm/không thấy nút: chỉnh "Độ giống" hoặc cắt lại ảnh mẫu cho sát hơn.
 - Phần mềm diệt virus có thể báo nhầm file .exe tạo bằng PyInstaller; thêm vào danh sách cho phép.
