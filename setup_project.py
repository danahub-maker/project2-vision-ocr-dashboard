import os
import sys
import pandas as pd

# UTF-8 출력 보장 (한글 및 이모지 깨짐 방지)
if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except AttributeError:
        pass

def setup_project():
    print("=" * 60)
    print("Project 2: Vision OCR Dashboard 실습 환경 구축을 시작합니다.")
    print("=" * 60)
    
    # 1. 생성할 결과물 폴더 정의
    target_dirs = [
        "data/ocr",
        "data/processed",
        "reports",
        "app",
        "final_output"
    ]
    
    # 폴더 생성
    for d in target_dirs:
        if not os.path.exists(d):
            os.makedirs(d, exist_ok=True)
            print(f"[생성 완료] 폴더가 성공적으로 생성되었습니다: {d}")
        else:
            print(f"[존재 확인] 폴더가 이미 존재합니다: {d}")
            
    print("-" * 60)
    
    # 2. 필수 원본 파일 및 데이터 검증
    gt_csv_path = "data/source_structured/ground_truth_multimodal_240.csv"
    receipts_dir = "data/input_images/receipts"
    surveys_dir = "data/input_images/surveys"
    
    validation_passed = True
    
    # 2-1. CSV 파일 검증
    if os.path.exists(gt_csv_path):
        try:
            df = pd.read_csv(gt_csv_path)
            row_count = len(df)
            print(f"[검증 통과] 원본 정답 파일 존재: {gt_csv_path} (총 {row_count}개 행)")
        except Exception as e:
            print(f"[검증 실패] 원본 정답 파일 읽기 실패: {e}")
            validation_passed = False
    else:
        print(f"[검증 실패] 원본 정답 파일이 누락되었습니다: {gt_csv_path}")
        validation_passed = False
        
    # 2-2. 영수증 이미지 폴더 및 파일 수 검증
    if os.path.exists(receipts_dir):
        receipt_images = [f for f in os.listdir(receipts_dir) if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
        print(f"[검증 통과] 영수증 이미지 폴더 존재: {receipts_dir} (이미지 {len(receipt_images)}장)")
        if len(receipt_images) != 120:
            print(f"  └ [주의] 영수증 이미지가 120장이 아닙니다 (현재 {len(receipt_images)}장)")
    else:
        print(f"[검증 실패] 영수증 이미지 폴더가 누락되었습니다: {receipts_dir}")
        validation_passed = False
        
    # 2-3. 수기 설문지 이미지 폴더 및 파일 수 검증
    if os.path.exists(surveys_dir):
        survey_images = [f for f in os.listdir(surveys_dir) if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
        print(f"[검증 통과] 설문지 이미지 폴더 존재: {surveys_dir} (이미지 {len(survey_images)}장)")
        if len(survey_images) != 120:
            print(f"  └ [주의] 설문지 이미지가 120장이 아닙니다 (현재 {len(survey_images)}장)")
    else:
        print(f"[검증 실패] 설문지 이미지 폴더가 누락되었습니다: {surveys_dir}")
        validation_passed = False
        
    print("-" * 60)
    if validation_passed:
        print("[최종 결과] 프로젝트 환경 준비가 성공적으로 완료되었습니다!")
        print("이제 다음 단계인 '원본 데이터와 이미지 매칭 검증'을 진행할 수 있습니다.")
    else:
        print("[최종 결과] 일부 오류나 누락 항목이 발견되었습니다. 위 검증 메시지를 확인해주세요.")
    print("=" * 60)

if __name__ == "__main__":
    setup_project()
