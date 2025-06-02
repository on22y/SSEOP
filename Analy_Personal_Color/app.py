# app.py
import cv2
import numpy as np
import tempfile
import os
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import StreamingResponse, PlainTextResponse
from fastapi.middleware.cors import CORSMiddleware # CORS 미들웨어 임포트
from analysis import ( # 이 모듈들이 현재 app.py와 같은 디렉토리에 있거나, Python 경로에 설정되어 있어야 합니다.
    estimate_true_skin_color,
    classify_personal_color,
    display_clothes_analysis_with_ratio,
)
from utils import get_face_skin_mask, extract_clothes_mask # 이 모듈도 마찬가지입니다.
# clothes_personal_color 모듈도 필요합니다.
from clothes_personal_color import classify_tone_by_hsv, tone_features

app = FastAPI(
    title="Human Interaction API",
    description="이미지를 업로드하면 실시간으로 얼굴 피부 보정/추정, 옷 색상 분석 결과를 PNG로 돌려줍니다.",
    version="0.1.0"
)

# --- CORS 설정 시작 ---
origins = [
    "http://localhost:3000",  # React 개발 서버 주소 (기본 포트)
    # 만약 React 개발 서버 포트가 다르다면 수정해주세요.
    # 예: "http://localhost:3001"
    # 실제 배포된 프론트엔드 주소가 있다면 추가
    # 예: "https://your-react-app-domain.com"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True, # True로 설정하면 쿠키/인증 헤더 등을 허용합니다.
    allow_methods=["*"],    # 모든 HTTP 메소드 (POST, GET 등)를 허용합니다.
    allow_headers=["*"],    # 모든 요청 헤더를 허용합니다.
)


 # --- /api/get_personal_and_clothes_tone 엔드포인트 ---
@app.post("/api/get_personal_and_clothes_tone", response_class=PlainTextResponse, summary="퍼스널 컬러와 옷 컬러 톤을 콤마로 반환")
async def get_personal_and_clothes_tone(
    selfie_file: UploadFile = File(...),
    paper_file: UploadFile = File(...)
):
    # decode selfie
    selfie_bytes = await selfie_file.read()
    nparr_selfie = np.frombuffer(selfie_bytes, np.uint8)
    selfie_bgr = cv2.imdecode(nparr_selfie, cv2.IMREAD_COLOR)
    if selfie_bgr is None:
        raise HTTPException(status_code=400, detail="셀카 이미지를 읽을 수 없습니다.")

    # decode paper to temp file
    paper_bytes = await paper_file.read()
    nparr_paper = np.frombuffer(paper_bytes, np.uint8)
    paper_bgr = cv2.imdecode(nparr_paper, cv2.IMREAD_COLOR)
    if paper_bgr is None:
        raise HTTPException(status_code=400, detail="종이 이미지를 읽을 수 없습니다.")
    tmp_paper = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
    tmp_paper_path = tmp_paper.name
    cv2.imwrite(tmp_paper_path, paper_bgr)
    tmp_paper.close()

    try:
        # --- tone_skin (from get_personal_color) ---
        face_mask, _ = get_face_skin_mask(selfie_bgr)
        if face_mask is None:
            raise HTTPException(status_code=500, detail="얼굴 피부 영역 추출 실패")
        est_skin_bgr, corrected_selfie, _, _, _ = estimate_true_skin_color(
            selfie_img_bgr=selfie_bgr,
            extracted_face_skin_mask=face_mask,
            reference_img_path=tmp_paper_path,
            target_color_ref_bgr=(169, 176, 141),
            paper_color_lower_bgr=np.array([20, 120, 20]),
            paper_color_upper_bgr=np.array([180, 255, 180]),
            min_paper_area_ratio_for_mask=0.03,
            contour_approx_epsilon_ratio_for_mask=0.025
        )
        if est_skin_bgr is None:
            raise HTTPException(status_code=500, detail="피부색 추정 실패")
        pc_result, _ = classify_personal_color(est_skin_bgr)
        tone_skin = pc_result.split()[0]

        # --- tone_clothes (from get_clothes_tone) ---
        if corrected_selfie is None:
            raise HTTPException(status_code=500, detail="피부색 보정 실패")
        clothes_mask, img_with_clothes = extract_clothes_mask(corrected_selfie)
        if clothes_mask is None:
            raise HTTPException(status_code=500, detail="옷 마스크 추출 실패")
        try:
            from analysis import get_dominant_colors_with_elbow_and_ratio
            best_k, dom_colors, dom_ratios = get_dominant_colors_with_elbow_and_ratio(
                corrected_selfie, clothes_mask, k_values_range=(2, 6), max_samples_for_elbow=3000
            )
        except Exception:
            best_k, dom_colors, dom_ratios = __import__("analysis").analysis.get_dominant_colors_with_elbow_and_ratio(
                corrected_selfie, clothes_mask, k_values_range=(2, 6), max_samples_for_elbow=3000
            )
        if not dom_colors:
            raise HTTPException(status_code=500, detail="옷 색상 추출 실패")
        rep_bgr = dom_colors[0]
        rep_bgr_np = np.uint8([[rep_bgr]])
        rep_hsv_cv = cv2.cvtColor(rep_bgr_np, cv2.COLOR_BGR2HSV)[0][0]
        raw_h = float(rep_hsv_cv[0]) * 2.0
        raw_s = float(rep_hsv_cv[1]) / 255.0 * 100.0
        raw_v = float(rep_hsv_cv[2]) / 255.0 * 100.0
        from clothes_personal_color import classify_tone_by_hsv, tone_features
        tone_clothes, _ = classify_tone_by_hsv((raw_h, raw_s, raw_v), tone_features)
        # Return both tones separated by comma
        return f"{tone_skin},{tone_clothes}"
    finally:
        if os.path.exists(tmp_paper_path):
            os.remove(tmp_paper_path)
            
# --- /api/get_personal_color 엔드포인트 ---
@app.post("/api/get_personal_color", response_class=PlainTextResponse, summary="퍼스널 컬러 텍스트만 반환")
async def get_personal_color(
    selfie_file: UploadFile = File(...),
    paper_file: UploadFile = File(...)
):
    # decode selfie
    selfie_bytes = await selfie_file.read()
    nparr_selfie = np.frombuffer(selfie_bytes, np.uint8)
    selfie_bgr = cv2.imdecode(nparr_selfie, cv2.IMREAD_COLOR)
    if selfie_bgr is None:
        raise HTTPException(status_code=400, detail="셀카 이미지를 읽을 수 없습니다.")

    # decode paper to temp file
    paper_bytes = await paper_file.read()
    nparr_paper = np.frombuffer(paper_bytes, np.uint8)
    paper_bgr = cv2.imdecode(nparr_paper, cv2.IMREAD_COLOR)
    if paper_bgr is None:
        raise HTTPException(status_code=400, detail="종이 이미지를 읽을 수 없습니다.")
    tmp_paper = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
    tmp_paper_path = tmp_paper.name
    cv2.imwrite(tmp_paper_path, paper_bgr)
    tmp_paper.close()

    try:
        # extract face mask
        face_mask, _ = get_face_skin_mask(selfie_bgr)
        if face_mask is None:
            raise HTTPException(status_code=500, detail="얼굴 피부 영역 추출 실패")

        # estimate_true_skin_color
        est_skin_bgr, _, _, _, _ = estimate_true_skin_color(
            selfie_img_bgr=selfie_bgr,
            extracted_face_skin_mask=face_mask,
            reference_img_path=tmp_paper_path,
            target_color_ref_bgr=(169, 176, 141),
            paper_color_lower_bgr=np.array([20, 120, 20]),
            paper_color_upper_bgr=np.array([180, 255, 180]),
            min_paper_area_ratio_for_mask=0.03,
            contour_approx_epsilon_ratio_for_mask=0.025
        )
        if est_skin_bgr is None:
            raise HTTPException(status_code=500, detail="피부색 추정 실패")

        # classify_personal_color
        pc_result, _ = classify_personal_color(est_skin_bgr)
        tone_name = pc_result.split()[0]
        return tone_name
    finally:
        if os.path.exists(tmp_paper_path):
            os.remove(tmp_paper_path)


# --- /api/get_clothes_image 엔드포인트 ---
@app.post("/api/get_clothes_image", summary="옷 분석 PNG만 반환")
async def get_clothes_image(
    selfie_file: UploadFile = File(...),
    paper_file: UploadFile = File(...)
):
    # decode selfie
    selfie_bytes = await selfie_file.read()
    nparr_selfie = np.frombuffer(selfie_bytes, np.uint8)
    selfie_bgr = cv2.imdecode(nparr_selfie, cv2.IMREAD_COLOR)
    if selfie_bgr is None:
        raise HTTPException(status_code=400, detail="셀카 이미지를 읽을 수 없습니다.")

    # decode paper to temp file
    paper_bytes = await paper_file.read()
    nparr_paper = np.frombuffer(paper_bytes, np.uint8)
    paper_bgr = cv2.imdecode(nparr_paper, cv2.IMREAD_COLOR)
    if paper_bgr is None:
        raise HTTPException(status_code=400, detail="종이 이미지를 읽을 수 없습니다.")
    tmp_paper = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
    tmp_paper_path = tmp_paper.name
    cv2.imwrite(tmp_paper_path, paper_bgr)
    tmp_paper.close()

    try:
        # face-correction
        face_mask, _ = get_face_skin_mask(selfie_bgr)
        if face_mask is None:
            raise HTTPException(status_code=500, detail="얼굴 피부 영역 추출 실패")

        est_skin_bgr, corrected_selfie, _, _, _ = estimate_true_skin_color(
            selfie_img_bgr=selfie_bgr,
            extracted_face_skin_mask=face_mask,
            reference_img_path=tmp_paper_path,
            target_color_ref_bgr=(169, 176, 141),
            paper_color_lower_bgr=np.array([20, 120, 20]),
            paper_color_upper_bgr=np.array([180, 255, 180]),
            min_paper_area_ratio_for_mask=0.03,
            contour_approx_epsilon_ratio_for_mask=0.025
        )
        if corrected_selfie is None:
            raise HTTPException(status_code=500, detail="피부색 보정 실패")

        # clothes pipeline
        clothes_mask, img_with_clothes = extract_clothes_mask(corrected_selfie)
        if clothes_mask is None:
            raise HTTPException(status_code=500, detail="옷 마스크 추출 실패")

        try:
            from analysis import get_dominant_colors_with_elbow_and_ratio
            best_k, dom_colors, dom_ratios = get_dominant_colors_with_elbow_and_ratio(
                corrected_selfie, clothes_mask, k_values_range=(2, 6), max_samples_for_elbow=3000
            )
        except Exception:
            best_k, dom_colors, dom_ratios = __import__("analysis").analysis.get_dominant_colors_with_elbow_and_ratio(
                corrected_selfie, clothes_mask, k_values_range=(2, 6), max_samples_for_elbow=3000
            )

        # create output PNG path "clothes_result.png"
        output_path = "clothes_result.png"
        display_clothes_analysis_with_ratio(
            image_for_contour_display_bgr=corrected_selfie,
            clothes_mask_display=clothes_mask,
            best_k_val=best_k,
            dominant_colors_bgr_list=dom_colors,
            color_sizes_ratio_list=dom_ratios,
            representative_color_bgr=dom_colors[0] if dom_colors else (0, 0, 0),
            output_path=output_path
        )
        if not os.path.exists(output_path):
            raise HTTPException(status_code=500, detail="clothes_result.png 생성 실패")
        return StreamingResponse(open(output_path, "rb"), media_type="image/png")
    finally:
        if os.path.exists(tmp_paper_path):
            os.remove(tmp_paper_path)

# --- /api/get_clothes_tone 엔드포인트 ---
@app.post("/api/get_clothes_tone", response_class=PlainTextResponse, summary="옷의 퍼스널 컬러 텍스트만 반환")
async def get_clothes_tone(
    selfie_file: UploadFile = File(...),
    paper_file: UploadFile = File(...)
):
    # decode selfie
    selfie_bytes = await selfie_file.read()
    nparr_selfie = np.frombuffer(selfie_bytes, np.uint8)
    selfie_bgr = cv2.imdecode(nparr_selfie, cv2.IMREAD_COLOR)
    if selfie_bgr is None:
        raise HTTPException(status_code=400, detail="셀카 이미지를 읽을 수 없습니다.")

    # decode paper to temp file
    paper_bytes = await paper_file.read()
    nparr_paper = np.frombuffer(paper_bytes, np.uint8)
    paper_bgr = cv2.imdecode(nparr_paper, cv2.IMREAD_COLOR)
    if paper_bgr is None:
        raise HTTPException(status_code=400, detail="종이 이미지를 읽을 수 없습니다.")
    tmp_paper = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
    tmp_paper_path = tmp_paper.name
    cv2.imwrite(tmp_paper_path, paper_bgr)
    tmp_paper.close()

    try:
        # 얼굴 마스크 추출 및 피부 보정된 셀카 얻기
        face_mask, _ = get_face_skin_mask(selfie_bgr)
        if face_mask is None:
            raise HTTPException(status_code=500, detail="얼굴 피부 영역 추출 실패")

        est_skin_bgr, corrected_selfie, _, _, _ = estimate_true_skin_color(
            selfie_img_bgr=selfie_bgr,
            extracted_face_skin_mask=face_mask,
            reference_img_path=tmp_paper_path,
            target_color_ref_bgr=(169, 176, 141),
            paper_color_lower_bgr=np.array([20, 120, 20]),
            paper_color_upper_bgr=np.array([180, 255, 180]),
            min_paper_area_ratio_for_mask=0.03,
            contour_approx_epsilon_ratio_for_mask=0.025
        )
        if corrected_selfie is None:
            raise HTTPException(status_code=500, detail="피부색 보정 실패")

        # 옷 마스크 추출
        clothes_mask, img_with_clothes = extract_clothes_mask(corrected_selfie)
        if clothes_mask is None:
            raise HTTPException(status_code=500, detail="옷 마스크 추출 실패")

        # 주요 색상 얻기
        try:
            from analysis import get_dominant_colors_with_elbow_and_ratio
            best_k, dom_colors, dom_ratios = get_dominant_colors_with_elbow_and_ratio(
                corrected_selfie, clothes_mask, k_values_range=(2, 6), max_samples_for_elbow=3000
            )
        except Exception:
            best_k, dom_colors, dom_ratios = __import__("analysis").analysis.get_dominant_colors_with_elbow_and_ratio(
                corrected_selfie, clothes_mask, k_values_range=(2, 6), max_samples_for_elbow=3000
            )
        if not dom_colors:
            raise HTTPException(status_code=500, detail="옷 색상 추출 실패")

        rep_bgr = dom_colors[0]
        # BGR -> HSV (OpenCV: H:0-179, S:0-255, V:0-255)
        rep_bgr_np = np.uint8([[rep_bgr]])
        rep_hsv_cv = cv2.cvtColor(rep_bgr_np, cv2.COLOR_BGR2HSV)[0][0]
        # Raw HSV 변환: H*2, S/255*100, V/255*100
        raw_h = float(rep_hsv_cv[0]) * 2.0
        raw_s = float(rep_hsv_cv[1]) / 255.0 * 100.0
        raw_v = float(rep_hsv_cv[2]) / 255.0 * 100.0

        # clothes_personal_color 모듈 사용하여 톤 분류
        from clothes_personal_color import classify_tone_by_hsv, tone_features
        tone_name, _ = classify_tone_by_hsv((raw_h, raw_s, raw_v), tone_features)
        return tone_name
    finally:
        if os.path.exists(tmp_paper_path):
            os.remove(tmp_paper_path)