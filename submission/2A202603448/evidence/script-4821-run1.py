import csv
import os

# Đường dẫn đến tệp dữ liệu
input_file = 'workspace/data/shipments.csv'
output_file = 'workspace/out/fees.csv'

# Mở tệp dữ liệu và đọc nội dung
with open(input_file, 'r', encoding='utf-8') as csvfile:
    reader = csv.DictReader(csvfile)
    fields = reader.fieldnames
    # Dữ liệu sẽ được ghi vào tệp đầu ra
    with open(output_file, 'w', encoding='utf-8') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fields + ['phí'])
        writer.writeheader()
        for row in reader:
            # Tính phí theo công thức
            phi = 15000 + 2000 * float(row['can_nang_kg']) + 300 * float(row['khoang_cach_km'])
            # Ghi dữ liệu vào tệp đầu ra
            writer.writerow({field: row[field] for field in fields} | {'phí': phi})