Recall, F1, FPR, FNR → vẫn không tính được, vì FN = 0 chỉ khi bạn chắc chắn model không bỏ sót frame nào có lửa — điều này không thể khẳng định nếu chỉ annotate trên output của model.

Nếu nói với reviewer: "chúng tôi chỉ có thể tính Precision vì annotation được thực hiện trên detection output, không phải trên toàn bộ video độc lập" — đây là cách trình bày trung thực và hợp lệ với bài báo khoa học.

