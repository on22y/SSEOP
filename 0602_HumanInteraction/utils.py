# utils.py

import cv2
import mediapipe as mp
import numpy as np
import os

# --- Mediapipe Face Mesh 설정 및 랜드마크 인덱스 ---
mp_face_mesh = mp.solutions.face_mesh

FACE_OVAL_INDICES = [
    10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288,
    397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150,
    136, 172, 58, 132, 93, 234, 127, 162
]

LIPS_LANDMARKS_INDICES = [
    61, 146, 91, 181, 84, 17, 314, 405, 321, 375,
    291, 308, 324, 318, 402, 317, 14, 87, 178, 88,
    95, 185, 40, 39, 37, 0, 267, 269, 270, 409, 415,
    310, 311, 312, 13, 82, 81, 42, 183, 78
]

# --------------------------------------------
# 1) 종이(배경) 마스크 추출 함수
# --------------------------------------------
def find_paper_contour_and_mask_refined(
    image_path, 
    blur_ksize=5, 
    canny_thresh1=30, 
    canny_thresh2=100, 
    contour_approx_epsilon_ratio=0.02,
    paper_color_lower_bgr=np.array([20, 100, 20]),
    paper_color_upper_bgr=np.array([180, 255, 180]),
    min_paper_area_ratio=0.05
):
    """
    주어진 이미지에서 종이(배경) 영역을 다음 순서로 찾는다:
      1) BGR 기준 색상 범위 마스크
      2) 모폴로지(open/close) → 엣지 검출 → 컨투어 검출
      3) 4각형 근사(approxPolyDP) + 영역·색상 겹침 점수 계산
      4) 최종 종이 컨투어가 없으면 색상 마스크에서 최대 영역을 사용
    반환값:
      img_with_contours_drawn: 검출한 컨투어를 그려 둔 원본 복사본 (BGR)
      edges: Canny edge 결과 (흑백)
      color_mask_closed: 컬러 기반 마스크 결과 (흑백)
      final_paper_mask: 최종 종이 마스크 (흑백, None인 경우 실패)
    """
    img_bgr = cv2.imread(image_path)
    if img_bgr is None:
        print(f"이미지를 로드할 수 없습니다: {image_path}")
        return None, None, None, None

    img_h, img_w = img_bgr.shape[:2]
    total_image_area = img_h * img_w

    # 1) 색상 마스크 생성 및 모폴로지
    color_mask = cv2.inRange(img_bgr, paper_color_lower_bgr, paper_color_upper_bgr)
    kernel_morph = np.ones((5,5), np.uint8)
    color_mask_opened = cv2.morphologyEx(color_mask, cv2.MORPH_OPEN, kernel_morph, iterations=2)
    color_mask_closed = cv2.morphologyEx(color_mask_opened, cv2.MORPH_CLOSE, kernel_morph, iterations=3)

    # 2) 그레이스케일 → 블러 → Canny 엣지
    img_gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    img_blurred = cv2.GaussianBlur(img_gray, (blur_ksize, blur_ksize), 0)
    edges = cv2.Canny(img_blurred, canny_thresh1, canny_thresh2)

    # 3) 엣지를 통해 컨투어 검출
    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        print("윤곽선을 찾을 수 없습니다.")
        return img_bgr, edges, color_mask_closed, None

    paper_contour = None
    best_score = 0
    img_with_contours_drawn = img_bgr.copy()

    for contour in contours:
        area = cv2.contourArea(contour)
        if area < min_paper_area_ratio * total_image_area:
            continue
        perimeter = cv2.arcLength(contour, True)
        if perimeter == 0:
            continue
        approx = cv2.approxPolyDP(contour, contour_approx_epsilon_ratio * perimeter, True)
        if len(approx) == 4:
            temp_contour_mask = np.zeros_like(img_gray)
            cv2.drawContours(temp_contour_mask, [approx], -1, 255, thickness=cv2.FILLED)
            intersection = cv2.bitwise_and(temp_contour_mask, color_mask_closed)
            overlap_ratio = (np.sum(intersection > 0) / np.sum(temp_contour_mask > 0)
                             if np.sum(temp_contour_mask > 0) > 0 else 0)
            cv2.drawContours(img_with_contours_drawn, [approx], -1, (0,0,255), 1)
            current_score = area * overlap_ratio
            if overlap_ratio > 0.7 and current_score > best_score:
                best_score = current_score
                paper_contour = approx

    # 4) 최종 종이 마스크 생성
    final_paper_mask = np.zeros_like(img_gray)
    if paper_contour is not None:
        cv2.drawContours(final_paper_mask, [paper_contour], -1, 255, thickness=cv2.FILLED)
        cv2.drawContours(img_with_contours_drawn, [paper_contour], -1, (0, 255, 0), 3)
        print("최종 종이 윤곽선을 찾았습니다.")
    else:
        print("최종 종이 윤곽선을 찾지 못했습니다. 색상 마스크를 대신 사용 시도.")
        # 색상 마스크에서 최대 영역으로 대체
        contours_from_color_mask, _ = cv2.findContours(color_mask_closed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if contours_from_color_mask:
            largest_color_blob = max(contours_from_color_mask, key=cv2.contourArea)
            perimeter = cv2.arcLength(largest_color_blob, True)
            approx_blob = cv2.approxPolyDP(largest_color_blob, contour_approx_epsilon_ratio * perimeter, True)
            if len(approx_blob) >= 4:
                cv2.drawContours(final_paper_mask, [approx_blob], -1, 255, thickness=cv2.FILLED)
                cv2.drawContours(img_with_contours_drawn, [approx_blob], -1, (255, 0, 0), 3)
                print("색상 마스크에서 가장 큰 영역을 사용했습니다.")
            else:
                final_paper_mask = color_mask_closed
                print("단순 색상 마스크를 최종 마스크로 사용합니다 (형태 필터링 실패).")
        else:
            final_paper_mask = None
            print("색상 마스크에서도 영역을 찾지 못했습니다.")

    return img_with_contours_drawn, edges, color_mask_closed, final_paper_mask


# --------------------------------------------
# 2) 공통 보조 함수
# --------------------------------------------
def shrink_points(points, shrink_ratio=0.05):
    """
    다각형 외곽선 좌표를 중심 방향으로 축소.
    주로 컨투어 영역을 내부로 조금 줄일 때 사용.
    """
    points_arr = np.array(points)
    if points_arr.ndim == 1:
        return points_arr
    if len(points_arr) < 3:
        return points_arr.astype(int)
    center = points_arr.mean(axis=0)
    shrunk_points = points_arr + (center - points_arr) * shrink_ratio
    return shrunk_points.astype(int)


def get_face_skin_mask(
    image_bgr, 
    face_oval_indices=FACE_OVAL_INDICES, 
    lips_landmarks_indices=LIPS_LANDMARKS_INDICES,
    num_skin_clusters=2, 
    skin_cluster_selection_method='largest'
):
    """
    Mediapipe Face Mesh로 초기 얼굴 영역(cheek_hull_contour) 추출 후,
    K-Means 클러스터링을 통해 피부색 클러스터를 골라 최종 피부 마스크 생성.

    Args:
      image_bgr: 입력 BGR 이미지
      face_oval_indices: 얼굴 외곽 랜드마크 인덱스 리스트
      lips_landmarks_indices: 입술 랜드마크 인덱스 리스트
      num_skin_clusters: KMeans 클러스터 수
      skin_cluster_selection_method: 'largest' (가장 큰 클러스터 선택) or 'lab_heuristic'(미구현)
    Returns:
      final_skin_mask: 피부 마스크 (이진, 0 또는 255)
      cheek_hull_contour: 시각화용 얼굴 외곽(ConvexHull)
    """
    h, w = image_bgr.shape[:2]
    image_rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)

    with mp_face_mesh.FaceMesh(
            static_image_mode=True, max_num_faces=1,
            refine_landmarks=True, min_detection_confidence=0.5
    ) as face_mesh:
        results = face_mesh.process(image_rgb)
        if not results.multi_face_landmarks:
            print("1단계: 얼굴을 찾을 수 없습니다.")
            return None, None

        face_landmarks = results.multi_face_landmarks[0]
        face_outline_coords = []
        for idx in face_oval_indices:
            lm = face_landmarks.landmark[idx]
            x = min(int(lm.x * w), w - 1)
            y = min(int(lm.y * h), h - 1)
            face_outline_coords.append((x, y))

        if len(face_outline_coords) < 3:
            print("1단계: 얼굴 윤곽 랜드마크를 충분히 얻지 못했습니다.")
            return None, None

        cheek_hull_points_np = np.array(face_outline_coords, dtype=np.int32)
        try:
            cheek_hull_contour = cv2.convexHull(cheek_hull_points_np)
        except Exception as e:
            print(f"1단계: Convex hull 계산 중 오류 발생: {e}.")
            cheek_hull_contour = cheek_hull_points_np

        # 초기 얼굴 마스크: convex hull 내부를 흰색(255)으로 채움
        initial_face_mask = np.zeros((h, w), dtype=np.uint8)
        cv2.fillPoly(initial_face_mask, [cheek_hull_contour], 255)

        # 입술 영역 마스크 추출 → 얼굴 마스크에서 제외
        lips_points_coords = []
        for idx in lips_landmarks_indices:
            lm = face_landmarks.landmark[idx]
            x = min(int(lm.x * w), w - 1)
            y = min(int(lm.y * h), h - 1)
            lips_points_coords.append((x, y))

        if len(lips_points_coords) >= 3:
            lips_points_expanded = shrink_points(lips_points_coords, shrink_ratio=-0.20)
            try:
                lips_hull_contour = cv2.convexHull(np.array(lips_points_expanded, dtype=np.int32))
                cv2.fillPoly(initial_face_mask, [lips_hull_contour], 0)
            except Exception as e:
                print(f"1단계: 입술 영역 처리 중 오류: {e}")

        # --- KMeans 클러스터링으로 피부색 클러스터 선택 ---
        face_pixels_bgr = image_bgr[initial_face_mask == 255]
        if len(face_pixels_bgr) < num_skin_clusters:
            print("1단계: 초기 얼굴 마스크 내 픽셀 수가 클러스터 수보다 적어 피부색 정제 불가. 초기 마스크 사용.")
            return initial_face_mask, cheek_hull_contour

        print(f"1단계: 피부색 정제를 위해 K-Means 클러스터링 시작 (k={num_skin_clusters})...")
        try:
            from sklearn.cluster import KMeans
            kmeans = KMeans(n_clusters=num_skin_clusters, random_state=42, n_init='auto')
            kmeans.fit(face_pixels_bgr)
        except Exception as e:
            print(f"1단계: K-Means 클러스터링 중 오류: {e}. 초기 마스크 사용.")
            return initial_face_mask, cheek_hull_contour

        final_skin_mask = np.zeros_like(initial_face_mask)

        if skin_cluster_selection_method == 'largest':
            unique_labels, counts = np.unique(kmeans.labels_, return_counts=True)
            if not counts.any():
                print("1단계: K-Means 레이블 카운트 실패. 초기 마스크 사용.")
                return initial_face_mask, cheek_hull_contour

            dominant_cluster_label = unique_labels[np.argmax(counts)]
            temp_mask_flat = (kmeans.labels_ == dominant_cluster_label)

            current_pixel_idx = 0
            for r in range(h):
                for c in range(w):
                    if initial_face_mask[r, c] == 255:
                        if temp_mask_flat[current_pixel_idx]:
                            final_skin_mask[r, c] = 255
                        current_pixel_idx += 1
            print("1단계: 가장 큰 색상 클러스터를 피부 영역으로 선택.")

        else:
            print(f"1단계: 알 수 없는 피부 클러스터 선택 방법: {skin_cluster_selection_method}. 초기 마스크 사용.")
            return initial_face_mask, cheek_hull_contour

        return final_skin_mask, cheek_hull_contour


# --------------------------------------------
# 3) 옷 영역 추출 관련 함수
# --------------------------------------------
def get_face_mask_for_clothes_extraction(image_bgr):
    """
    Mediapipe Face Mesh를 사용하여 얼굴 전체 마스크 생성 (옷 추출용).
    실패할 경우 빈 마스크 반환.
    """
    h, w = image_bgr.shape[:2]
    image_rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
    with mp.solutions.face_mesh.FaceMesh(static_image_mode=True, max_num_faces=1, refine_landmarks=False) as face_mesh:
        results = face_mesh.process(image_rgb)
        if not results.multi_face_landmarks:
            print("옷 추출 단계: 얼굴 랜드마크를 찾을 수 없어 얼굴 마스크 생성에 실패했습니다.")
            return None

        face_landmarks = results.multi_face_landmarks[0]
        face_points = []
        for lm in face_landmarks.landmark:
            x, y = int(lm.x * w), int(lm.y * h)
            face_points.append((x, y))

        if not face_points:
            print("옷 추출 단계: 얼굴 랜드마크 포인트가 없습니다.")
            return None

        try:
            face_hull = cv2.convexHull(np.array(face_points, dtype=np.int32))
        except Exception as e:
            print(f"얼굴 convex hull 생성 중 오류: {e}. 바운딩 박스로 대체합니다.")
            rect = cv2.boundingRect(np.array(face_points, dtype=np.int32))
            x_rect, y_rect, w_rect, h_rect = rect
            face_hull = np.array([
                [x_rect, y_rect], [x_rect+w_rect, y_rect],
                [x_rect+w_rect, y_rect+h_rect], [x_rect, y_rect+h_rect]
            ], dtype=np.int32)

        face_mask = np.zeros((h, w), dtype=np.uint8)
        cv2.fillPoly(face_mask, [face_hull], 255)
        return face_mask


def get_segmentation_mask_for_clothes_extraction(image_bgr):
    """
    Mediapipe Selfie Segmentation을 사용하여 인물 마스크 생성 (옷 추출용).
    """
    image_rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
    with mp.solutions.selfie_segmentation.SelfieSegmentation(model_selection=0) as selfie_seg:
        results = selfie_seg.process(image_rgb)
        if results.segmentation_mask is None:
            print("옷 추출 단계: Selfie Segmentation 마스크를 얻지 못했습니다.")
            return None
        person_mask = (results.segmentation_mask > 0.6).astype(np.uint8) * 255
        return person_mask


def extract_clothes_mask(image_bgr):
    """
    1) Selfie Segmentation으로 인물 전체 마스크(person_mask) 생성
    2) Face Mesh로 얼굴 마스크(face_mask_for_clothes) 생성 → 확장하여(person_mask에서 제외)
    3) 남은 영역 중 옷 후보 마스크를 Morphology 연산으로 정제 → 최종 옷 마스크 반환
    Returns:
      final_clothes_mask: 이진 마스크 (0/255)
      image_with_clothes_mask_applied: 원본 이미지에 마스크를 적용한 결과 (BGR)
    """
    h, w = image_bgr.shape[:2]
    person_mask = get_segmentation_mask_for_clothes_extraction(image_bgr)
    if person_mask is None:
        print("옷 추출 단계: 인물 전체 마스크 생성 실패.")
        return None, None

    face_mask_for_clothes = get_face_mask_for_clothes_extraction(image_bgr)
    if face_mask_for_clothes is None:
        print("옷 추출 단계: 얼굴 마스크 생성 실패. 인물 마스크 상단을 제거하는 방식으로 대체.")
        temp_face_region_height = h // 3
        expanded_face_mask = np.zeros_like(person_mask)
        expanded_face_mask[:temp_face_region_height, :] = 255
        expanded_face_mask = cv2.bitwise_and(expanded_face_mask, person_mask)
    else:
        kernel_dilate_face = np.ones((25,25), np.uint8)
        expanded_face_mask = cv2.dilate(face_mask_for_clothes, kernel_dilate_face, iterations=2)

    clothes_candidate_mask = cv2.subtract(person_mask, expanded_face_mask)

    # 얼굴 아래쪽 일정 영역만 옷 영역으로 고려
    if face_mask_for_clothes is not None:
        face_coords = cv2.findNonZero(face_mask_for_clothes)
        if face_coords is not None:
            x_face, y_face, w_face, h_face = cv2.boundingRect(face_coords)
            y_start_clothes = max(0, y_face + h_face - int(h_face * 0.3))
            y_end_clothes = min(h, y_start_clothes + int(h_face * 2.0))
        else:
            y_start_clothes, y_end_clothes = h // 4, h
    else:
        y_start_clothes, y_end_clothes = h // 3, h

    clothes_mask_roi_restricted = np.zeros_like(clothes_candidate_mask)
    if y_start_clothes < y_end_clothes:
        clothes_mask_roi_restricted[y_start_clothes:y_end_clothes, :] = clothes_candidate_mask[y_start_clothes:y_end_clothes, :]
    else:
        clothes_mask_roi_restricted = clothes_candidate_mask.copy()
        print("옷 추출 ROI 설정 오류, 후보 마스크 전체 사용.")

    kernel_morph_clothes = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    clothes_mask_opened = cv2.morphologyEx(clothes_mask_roi_restricted, cv2.MORPH_OPEN, kernel_morph_clothes, iterations=1)
    final_clothes_mask = cv2.morphologyEx(clothes_mask_opened, cv2.MORPH_CLOSE, kernel_morph_clothes, iterations=3)

    contours, _ = cv2.findContours(final_clothes_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if contours:
        largest_contour = max(contours, key=cv2.contourArea)
        min_area_threshold = image_bgr.shape[0] * image_bgr.shape[1] * 0.01
        if cv2.contourArea(largest_contour) > min_area_threshold:
            temp_mask = np.zeros_like(final_clothes_mask)
            cv2.drawContours(temp_mask, [largest_contour], -1, 255, thickness=cv2.FILLED)
            final_clothes_mask = temp_mask
        else:
            print("가장 큰 옷 영역이 너무 작아 필터링하지 않습니다.")
    else:
        print("옷 영역에서 컨투어를 찾지 못했습니다.")

    image_with_clothes_mask_applied = cv2.bitwise_and(image_bgr, image_bgr, mask=final_clothes_mask)
    return final_clothes_mask, image_with_clothes_mask_applied


# --------------------------------------------
# 4) (참고용) HaarCascade + GrabCut 얼굴·목 마스크
# --------------------------------------------
def get_face_neck_mask_haar_grabcut(image_bgr):
    """
    Haar Cascade로 얼굴 영역 검출 → GrabCut으로 얼굴+목 마스크 생성
    (현재 main 파이프라인에서는 사용되지 않음; 필요 시 utils.extract_clothes_mask 등에 통합 가능)
    """
    h, w = image_bgr.shape[:2]
    haar_cascade_path = os.path.join(cv2.data.haarcascades, 'haarcascade_frontalface_default.xml')
    if not os.path.exists(haar_cascade_path):
        print(f"Haar Cascade 파일을 찾을 수 없습니다: {haar_cascade_path}")
        return None

    face_cascade = cv2.CascadeClassifier(haar_cascade_path)
    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
    faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(30,30))
    if len(faces) == 0:
        print("get_face_neck_mask_haar_grabcut: 얼굴을 찾을 수 없습니다.")
        return None

    (x, y, fw, fh) = faces[0]
    y2 = min(h, y + fh + int(fh * 0.6))
    rect_w = fw
    rect_h = y2 - y
    if rect_w <= 0 or rect_h <= 0:
        print("get_face_neck_mask_haar_grabcut: 유효하지 않은 사각형 크기입니다.")
        return None

    rect = (x, y, rect_w, rect_h)
    grabcut_mask = np.zeros((h, w), np.uint8)
    bgdModel = np.zeros((1, 65), np.float64)
    fgdModel = np.zeros((1, 65), np.float64)
    try:
        cv2.grabCut(image_bgr, grabcut_mask, rect, bgdModel, fgdModel, 5, cv2.GC_INIT_WITH_RECT)
    except Exception as e:
        print(f"GrabCut 실행 중 오류 발생: {e}")
        return None

    final_mask = np.where(
        (grabcut_mask == cv2.GC_PR_BGD) | (grabcut_mask == cv2.GC_BGD),
        0, 1
    ).astype('uint8') * 255

    return final_mask