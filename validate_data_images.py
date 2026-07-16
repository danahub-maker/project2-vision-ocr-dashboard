import os
import sys
import pandas as pd

# UTF-8 출력 보장 (한글 및 특수기호 깨짐 방지)
if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except AttributeError:
        pass

def run_validation():
    print("=" * 70)
    print("Step 2: 원본 데이터와 이미지 파일 매칭 검증을 시작합니다.")
    print("=" * 70)

    csv_path = "data/source_structured/ground_truth_multimodal_240.csv"
    receipts_dir = "data/input_images/receipts"
    surveys_dir = "data/input_images/surveys"
    report_path = "reports/data_image_validation_report.txt"

    # 결과물 디렉토리 보장
    os.makedirs(os.path.dirname(report_path), exist_ok=True)

    # 1. CSV 로드
    if not os.path.exists(csv_path):
        print(f"[오류] 정답 CSV 파일이 존재하지 않습니다: {csv_path}")
        return

    df = pd.read_csv(csv_path)
    total_rows = len(df)

    report_lines = []
    report_lines.append("=" * 80)
    report_lines.append("        Project 2: 원본 데이터 및 이미지 파일 매칭 무결성 검증 리포트")
    report_lines.append("=" * 80)
    report_lines.append(f"분석 일시: 2026-07-16")
    report_lines.append(f"대상 CSV: {csv_path} (총 행 수: {total_rows})")
    report_lines.append("-" * 80)

    # 1-1. record_id 중복 확인
    duplicate_records = df[df.duplicated('record_id', keep=False)]
    duplicate_count = df.duplicated('record_id').sum()
    report_lines.append(f"1. record_id 중복 검사: 발견된 중복 행 {duplicate_count}건")
    
    dup_table_markdown = ""
    if duplicate_count > 0:
        report_lines.append("   [중복 리스트]")
        dup_table_markdown += "| record_id | document_type | image_filename |\n|---|---|---|\n"
        for idx, row in duplicate_records.iterrows():
            report_lines.append(f"   - ID: {row['record_id']}, 문서유형: {row['document_type']}, 파일명: {row['image_filename']}")
            dup_table_markdown += f"| {row['record_id']} | {row['document_type']} | {row['image_filename']} |\n"
    else:
        report_lines.append("   -> 중복된 record_id가 없습니다. (무결함)")

    report_lines.append("-" * 80)

    # 1-2. 확장자 검사
    allowed_extensions = ['.jpg', '.jpeg', '.png']
    invalid_extensions = []
    
    for idx, row in df.iterrows():
        filename = str(row['image_filename'])
        ext = os.path.splitext(filename)[1].lower()
        if ext not in allowed_extensions:
            invalid_extensions.append({
                'record_id': row['record_id'],
                'image_filename': filename,
                'extension': ext
            })

    report_lines.append(f"2. 파일 확장자 유효성 검사: 허용되지 않은 확장자 {len(invalid_extensions)}건")
    ext_table_markdown = ""
    if len(invalid_extensions) > 0:
        report_lines.append("   [허용 외 확장자 파일 리스트]")
        ext_table_markdown += "| record_id | image_filename | 잘못된 확장자 |\n|---|---|---|\n"
        for item in invalid_extensions:
            report_lines.append(f"   - ID: {item['record_id']}, 파일명: {item['image_filename']}, 확장자: {item['extension']}")
            ext_table_markdown += f"| {item['record_id']} | {item['image_filename']} | {item['extension']} |\n"
    else:
        report_lines.append("   -> 모든 이미지 파일의 확장자가 유효합니다. (JPG, JPEG, PNG)")

    report_lines.append("-" * 80)

    # 1-3. 이미지 파일 실제 존재 여부 검사 (누락 이미지 검사)
    missing_images = []
    for idx, row in df.iterrows():
        filepath = row['image_filename']
        # 윈도우/리눅스 경로 호환을 위해 슬래시 변환 적용
        filepath_normalized = os.path.normpath(filepath)
        if not os.path.exists(filepath_normalized):
            missing_images.append({
                'record_id': row['record_id'],
                'document_type': row['document_type'],
                'expected_path': filepath
            })

    report_lines.append(f"3. 이미지 파일 존재 검사 (CSV -> 실제 파일): 누락 이미지 {len(missing_images)}건")
    missing_table_markdown = ""
    if len(missing_images) > 0:
        report_lines.append("   [누락 이미지 리스트]")
        missing_table_markdown += "| record_id | document_type | 예상 경로 |\n|---|---|---|\n"
        for item in missing_images:
            report_lines.append(f"   - ID: {item['record_id']}, 유형: {item['document_type']}, 누락경로: {item['expected_path']}")
            missing_table_markdown += f"| {item['record_id']} | {item['document_type']} | {item['expected_path']} |\n"
    else:
        report_lines.append("   -> CSV에 등록된 모든 이미지 파일이 물리적 폴더 내에 정확히 존재합니다.")

    report_lines.append("-" * 80)

    # 1-4. 교차 검증 (실제 폴더 내에 있지만 CSV에 매칭되지 않은 낙오 이미지 검사)
    csv_image_paths = set(os.path.normpath(path) for path in df['image_filename'].dropna())
    
    orphaned_images = []
    
    # 영수증 폴더 스캔
    if os.path.exists(receipts_dir):
        for f in os.listdir(receipts_dir):
            full_path = os.path.normpath(os.path.join(receipts_dir, f))
            if os.path.isfile(full_path) and f.lower().endswith(('.jpg', '.jpeg', '.png')):
                if full_path not in csv_image_paths:
                    orphaned_images.append({'folder': 'receipts', 'filename': f, 'path': full_path})
                    
    # 설문지 폴더 스캔
    if os.path.exists(surveys_dir):
        for f in os.listdir(surveys_dir):
            full_path = os.path.normpath(os.path.join(surveys_dir, f))
            if os.path.isfile(full_path) and f.lower().endswith(('.jpg', '.jpeg', '.png')):
                if full_path not in csv_image_paths:
                    orphaned_images.append({'folder': 'surveys', 'filename': f, 'path': full_path})

    report_lines.append(f"4. 미등록 이미지 검사 (실제 폴더 -> CSV 매칭): 미등록 파일 {len(orphaned_images)}건")
    orphaned_table_markdown = ""
    if len(orphaned_images) > 0:
        report_lines.append("   [CSV 미등록 물리 파일 리스트]")
        orphaned_table_markdown += "| 폴더 | 파일명 | 실제 경로 |\n|---|---|---|\n"
        for item in orphaned_images:
            report_lines.append(f"   - 폴더: {item['folder']}, 파일명: {item['filename']}")
            orphaned_table_markdown += f"| {item['folder']} | {item['filename']} | {item['path']} |\n"
    else:
        report_lines.append("   -> 실제 이미지 폴더 내에 CSV에 누락된 미등록 파일이 존재하지 않습니다.")

    report_lines.append("=" * 80)
    
    # 최종 무결성 요약 작성
    if duplicate_count == 0 and len(invalid_extensions) == 0 and len(missing_images) == 0 and len(orphaned_images) == 0:
        report_lines.append("결론: [무결성 완전 충족] 정답 정형 데이터와 물리 이미지 데이터가 100% 매칭되며 완벽한 상태입니다.")
    else:
        report_lines.append("결론: [무결성 깨짐] 불일치나 누락이 감지되었습니다. 위 목록을 확인하고 수정해야 합니다.")
    report_lines.append("=" * 80)

    # 2. 리포트 텍스트 파일 저장
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("\n".join(report_lines))

    # 3. 콘솔에도 출력
    print(f"[작성 완료] 검증 결과 리포트가 {report_path} 파일에 저장되었습니다.")
    print("\n".join(report_lines))

    return {
        'duplicates': duplicate_count,
        'invalid_exts': len(invalid_extensions),
        'missing_imgs': len(missing_images),
        'orphaned_imgs': len(orphaned_images),
        'dup_table': dup_table_markdown,
        'ext_table': ext_table_markdown,
        'missing_table': missing_table_markdown,
        'orphaned_table': orphaned_table_markdown
    }

if __name__ == "__main__":
    run_validation()
