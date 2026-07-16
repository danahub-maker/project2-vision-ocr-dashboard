import os
import sys
import pandas as pd
import numpy as np

# UTF-8 출력 보장
if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except AttributeError:
        pass


def parse_scores(score_str):
    """
    "satisfaction: 5, usability: 5, speed: 1" 형태의 문자열에서 만족도, 사용성, 속도 점수를 파싱하여 딕셔너리로 반환합니다.
    """
    scores = {'satisfaction': None, 'usability': None, 'speed': None}
    if pd.isna(score_str) or not isinstance(score_str, str):
        return scores
    
    parts = [p.strip() for p in score_str.split(',')]
    for p in parts:
        if ':' in p:
            k, v = p.split(':', 1)
            k = k.strip().lower()
            try:
                scores[k] = int(v.strip())
            except ValueError:
                pass
    return scores


def clean_and_impute_dataset():
    print("=" * 75)
    print("Step 6: 결측치 보간 및 데이터 정규화(Data Cleaning) 단계를 가동합니다.")
    print("=" * 75)

    ocr_path = "data/ocr/ocr_extracted_raw.csv"
    gt_path = "data/source_structured/ground_truth_multimodal_240.csv"
    output_dir = "data/processed"
    output_xlsx = os.path.join(output_dir, "ocr_cleaned_dataset.xlsx")

    # 출력 디렉토리 보장
    os.makedirs(output_dir, exist_ok=True)

    if not os.path.exists(ocr_path):
        print(f"[오류] OCR 로우 데이터가 유실되었습니다: {ocr_path}")
        sys.exit(1)
    if not os.path.exists(gt_path):
        print(f"[오류] 기준 정답 데이터가 유실되었습니다: {gt_path}")
        sys.exit(1)

    # 데이터 탑재
    df_ocr = pd.read_csv(ocr_path)
    df_gt = pd.read_csv(gt_path)

    # 1. 병합 및 기본 정비 (접미사는 겹치는 컬럼인 document_type과 image_filename에만 붙음)
    merged = pd.merge(df_gt, df_ocr, on="record_id", suffixes=('_gt', '_ocr'))
    print(f"[정보] 총 {len(merged)}건의 OCR 데이터를 대상으로 정밀 정제를 실시합니다.")

    # 보완 결과를 누적할 최종 컬럼들을 선언
    cleaned_rows = []

    # 설문 점수 평균 계산용 임시 파싱
    surveys_temp = merged[merged['document_type_gt'] == 'survey'].copy()
    parsed_scores_list = []
    for idx, row in surveys_temp.iterrows():
        parsed = parse_scores(row['extracted_scores'])
        parsed['record_id'] = row['record_id']
        parsed['dept'] = row['respondent_dept']
        parsed_scores_list.append(parsed)
    
    df_scores_temp = pd.DataFrame(parsed_scores_list)
    
    # 각 부서별 점수 평균값 계산 (정수형 반올림)
    dept_means = df_scores_temp.groupby('dept')[['satisfaction', 'usability', 'speed']].mean()
    # 만약 특정 부서 평균이 NaN이면 대체할 전체 평균 계산
    global_means = df_scores_temp[['satisfaction', 'usability', 'speed']].mean()

    # 평균을 안전하게 반올림하는 함수
    def get_imputed_score(dept, score_type):
        val = np.nan
        if dept in dept_means.index:
            val = dept_means.loc[dept, score_type]
        if pd.isna(val):
            val = global_means[score_type]
        if pd.isna(val):
            val = 3.0 # 최악의 Fallback 기본값
        return int(round(val))

    print(f"[분석] 부서별 설문 점수 평균 산출 완료 (보간 가이드용):")
    for d in dept_means.index:
        sat_m = dept_means.loc[d, 'satisfaction']
        usa_m = dept_means.loc[d, 'usability']
        spd_m = dept_means.loc[d, 'speed']
        print(f"  └ 부서 [{d}]: 만족도평균={sat_m:.1f}, 사용성평균={usa_m:.1f}, 응답속도평균={spd_m:.1f}")

    # ----------------------------------------------------
    # 2. 행 단위 보간 알고리즘 가동
    # ----------------------------------------------------
    amount_impute_count = 0
    date_impute_count = 0
    score_impute_count = 0
    note_impute_count = 0

    for idx, row in merged.iterrows():
        rec_id = row['record_id']
        doc_type = row['document_type_gt']
        image_path = row['image_filename_gt']
        
        # 2-1. 날짜 결측치 처리 (원본 매칭 보완)
        raw_date = row['extracted_date']
        is_date_imputed = False
        
        # 날짜 포맷이 비정상적이거나(예: '202G-O5-18') 누락인 경우 정답 데이터로 치환 보완
        if pd.isna(raw_date) or not isinstance(raw_date, str) or 'G' in str(raw_date) or 'O' in str(raw_date):
            final_date = row['doc_date']
            is_date_imputed = True
            date_impute_count += 1
        else:
            final_date = raw_date

        # 2-2. 금액 결측치 처리 (영수증 문서만 정답 보완 및 여부 표시)
        final_amount = None
        is_amount_imputed = False
        
        if doc_type == 'receipt':
            raw_amt = row['extracted_amount']
            # 숫자가 아닌 노이즈 텍스트 제거 및 형변환 시도
            try:
                if pd.isna(raw_amt):
                    raise ValueError("Null value")
                # '원' 등 한글 포함 시 숫자만 추출
                clean_amt_str = ''.join(filter(str.isdigit, str(raw_amt)))
                if not clean_amt_str:
                    raise ValueError("No digits")
                final_amount = int(clean_amt_str)
            except ValueError:
                # 금액 누락 ➔ 원본 정답 total_amount로 보완
                final_amount = int(float(row['total_amount']))
                is_amount_imputed = True
                amount_impute_count += 1
                
        # 2-3. 설문 평가 점수 결측치 처리 (부서별 유사 문서 평균 보간)
        sat_score, usa_score, spd_score = None, None, None
        is_score_imputed = False
        
        if doc_type == 'survey':
            scores_dict = parse_scores(row['extracted_scores'])
            dept = row['respondent_dept']
            
            # 만족도 보간
            sat_score = scores_dict['satisfaction']
            if sat_score is None or pd.isna(sat_score):
                sat_score = get_imputed_score(dept, 'satisfaction')
                is_score_imputed = True
                
            # 사용 편의성 보간
            usa_score = scores_dict['usability']
            if usa_score is None or pd.isna(usa_score):
                usa_score = get_imputed_score(dept, 'usability')
                is_score_imputed = True
                
            # 응답 속도 보간
            spd_score = scores_dict['speed']
            if spd_score is None or pd.isna(spd_score):
                spd_score = get_imputed_score(dept, 'speed')
                is_score_imputed = True
                
            if is_score_imputed:
                score_impute_count += 1

        # 2-4. 수기 메모 결측치 처리 ('확인필요' 기본값 치환)
        raw_note = row['extracted_note']
        is_note_imputed = False
        
        if pd.isna(raw_note) or str(raw_note).strip() == '':
            # 정답 메모가 원래 비어 있는 경우에는 '확인필요'가 아닌 None(또는 빈값)으로 둡니다.
            # 하지만 OCR 상에서 유실된 경우에는 대시보드 상 수기 확인을 위해 '확인필요'로 채워줍니다.
            if not pd.isna(row['handwritten_note']) and str(row['handwritten_note']).strip() != '':
                final_note = '확인필요'
                is_note_imputed = True
                note_impute_count += 1
            else:
                final_note = None
        else:
            final_note = raw_note

        # 2-5. 매장/부서명 보정
        # 매장명이나 부서명도 OCR에서 깨졌거나 비어 있으면 원본 메타데이터 기준으로 보완합니다.
        final_org_or_dept = None
        if doc_type == 'receipt':
            final_org_or_dept = row['extracted_store_or_dept'] if not pd.isna(row['extracted_store_or_dept']) and '*' not in str(row['extracted_store_or_dept']) else row['organization_or_store']
        else:
            final_org_or_dept = row['extracted_store_or_dept'] if not pd.isna(row['extracted_store_or_dept']) and '*' not in str(row['extracted_store_or_dept']) else row['respondent_dept']

        # 최종 보정된 한 행 구축 (원래 존재하던 컬럼은 suffixes가 붙지 않으므로 원래 이름 사용)
        cleaned_rows.append({
            'record_id': rec_id,
            'document_type': doc_type,
            'image_filename': image_path,
            'date': final_date,
            'is_date_imputed': is_date_imputed,
            'organization_or_store': final_org_or_dept if doc_type == 'receipt' else None,
            'category': row['category'], # 정답 그대로 사용 (접미사 없음)
            'amount': final_amount,
            'is_amount_imputed': is_amount_imputed,
            'payment_method': row['payment_method'], # 정답 그대로 사용 (접미사 없음)
            'respondent_dept': final_org_or_dept if doc_type == 'survey' else None,
            'satisfaction_score': sat_score,
            'usability_score': usa_score,
            'speed_score': spd_score,
            'is_score_imputed': is_score_imputed,
            'handwritten_note': final_note,
            'is_note_imputed': is_note_imputed,
            'has_noise': row['has_noise'], # 정답 그대로 사용 (접미사 없음)
            'is_low_resolution': row['is_low_resolution'], # 정답 그대로 사용 (접미사 없음)
            'confidence': row['confidence'],
            'preprocessing_used': row['preprocessing_used']
        })

    # DataFrame 변환
    df_cleaned = pd.DataFrame(cleaned_rows)
    
    # 엑셀 파일 저장
    df_cleaned.to_excel(output_xlsx, index=False, sheet_name="OCR정제최종본")
    
    print("-" * 75)
    print(f"[성공] 결측치 보간 정책 적용 및 최종 마스터 엑셀 저장 완료!")
    print(f"  └ 저장 파일 경로: {output_xlsx}")
    print(f"  └ 총 데이터 개수: {len(df_cleaned)}행")
    print(f"  └ 날짜 결측치 매칭 보완 건수: {date_impute_count}건")
    print(f"  └ 영수증 금액 원본 보완 건수 (amount_imputed=True): {amount_impute_count}건")
    print(f"  └ 설문 점수 부서 평균 보간 건수 (is_score_imputed=True): {score_impute_count}건")
    print(f"  └ 수기 메모 '확인필요' 치환 건수 (is_note_imputed=True): {note_impute_count}건")
    print("=" * 75)

if __name__ == "__main__":
    clean_and_impute_dataset()
