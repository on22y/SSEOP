# analysis.py

import cv2
import numpy as np
import matplotlib.pyplot as plt
from sklearn.cluster import KMeans
from colorsys import rgb_to_hls
import os

from utils import find_paper_contour_and_mask_refined

# --------------------------------------------
# 1) 피부색 보정 및 추정 함수
# --------------------------------------------
def estimate_true_skin_color(
    selfie_img_bgr, 
    extracted_face_skin_mask, 
    reference_img_path, 
    target_color_ref_bgr=(170, 180, 160),
    paper_color_lower_bgr=np.array([20, 120, 20]), 
    paper_color_upper_bgr=np.array([180, 255, 180]),
    min_paper_area_ratio_for_mask=0.03,
    contour_approx_epsilon_ratio_for_mask=0.025,
    min_scale_factor_clip=0.4,
    max_scale_factor_clip=1.6
):
    """
    2단계: 정제된 종이 마스크를 이용해 참조 이미지(reference_img_path)에서
    실제 종이 색상 평균을 계산 → 타겟 컬러(target_color_ref_bgr)와 비교하여
    단일 전역 스케일 팩터 계산 → 셀카(selfie_img_bgr)에 적용 → 최종 ROI 기반 피부색 추출.
    반환값:
      estimated_skin_color_bgr_final: 최종 추정 피부색 (int 튜플, BGR)
      corrected_selfie_uint8_full: 보정된 셀카 이미지 (uint8 BGR)
      roi_center_for_display: 최종 ROI 중심 좌표 (x, y) 또는 None
      roi_radius_for_display: ROI 원 반지름 또는 0
      reference_img_bgr_orig: 원본 참조 이미지 (BGR)
    """
    if selfie_img_bgr is None or extracted_face_skin_mask is None:
        print("2단계: 입력 이미지 또는 마스크가 없어 진행 불가.")
        return None, None, None, None, None

    print("\n--- 2단계: 퍼스널 컬러 보정 (정제된 종이 마스크 + 단일 전역 스케일) ---")

    # 원본 셀카 float32
    h_selfie, w_selfie = selfie_img_bgr.shape[:2]
    selfie_float_full = selfie_img_bgr.astype(np.float32)

    # 참조 이미지 로드
    reference_img_bgr_orig = cv2.imread(reference_img_path)
    if reference_img_bgr_orig is None:
        print(f"참조 이미지를 로드할 수 없습니다: {reference_img_path}")
        return None, selfie_img_bgr, None, None, None

    # 종이 마스크 추출
    _, _, _, final_paper_mask = find_paper_contour_and_mask_refined(
        image_path=reference_img_path,
        paper_color_lower_bgr=paper_color_lower_bgr,
        paper_color_upper_bgr=paper_color_upper_bgr,
        min_paper_area_ratio=min_paper_area_ratio_for_mask,
        contour_approx_epsilon_ratio=contour_approx_epsilon_ratio_for_mask
    )

    # 실제 종이 색상 평균 계산
    avg_true_paper_color_bgr = np.array([128,128,128], dtype=np.float32)  # 기본값
    if final_paper_mask is not None:
        paper_pixels_bgr = reference_img_bgr_orig[final_paper_mask == 255]
        if paper_pixels_bgr.size >= 30:  # 최소 픽셀 수 확인
            avg_true_paper_color_bgr = np.mean(paper_pixels_bgr, axis=0).astype(np.float32)
        else:
            print("정제된 종이 마스크 영역에서 충분한 픽셀을 찾지 못했습니다. 대체 로직 사용.")
            ref_h, ref_w = reference_img_bgr_orig.shape[:2]
            center_pixels = reference_img_bgr_orig[
                ref_h//4:3*ref_h//4, 
                ref_w//4:3*ref_w//4
            ]
            if center_pixels.size > 0:
                avg_true_paper_color_bgr = np.mean(center_pixels, axis=(0,1)).astype(np.float32)
            else:
                print("대체 로직 (중앙 영역)으로도 평균색 계산 실패.")
    else:
        print("참조 이미지에서 최종 종이 마스크를 생성하지 못했습니다. 대체 로직 사용.")
        ref_h, ref_w = reference_img_bgr_orig.shape[:2]
        center_pixels = reference_img_bgr_orig[
            ref_h//4:3*ref_h//4, 
            ref_w//4:3*ref_w//4
        ]
        if center_pixels.size > 0:
            avg_true_paper_color_bgr = np.mean(center_pixels, axis=(0,1)).astype(np.float32)
        else:
            print("대체 로직 (중앙 영역)으로도 평균색 계산 실패.")

    print(f"추출된 실제 종이 영역 평균 색상 (BGR): {avg_true_paper_color_bgr.astype(int)}")

    # 전역 스케일 팩터 계산 (BGR 채널별)
    epsilon = 1e-6
    global_scale_factors = np.array(target_color_ref_bgr, dtype=np.float32) / (avg_true_paper_color_bgr + epsilon)
    global_scale_factors = np.clip(global_scale_factors, min_scale_factor_clip, max_scale_factor_clip)
    print(f"계산된 단일 전역 스케일 팩터 (BGR): {global_scale_factors}")

    # 보정된 셀카 생성
    corrected_selfie_float = selfie_float_full.copy()
    corrected_selfie_float[:, :, 0] *= global_scale_factors[0]
    corrected_selfie_float[:, :, 1] *= global_scale_factors[1]
    corrected_selfie_float[:, :, 2] *= global_scale_factors[2]
    corrected_selfie_uint8_full = np.clip(corrected_selfie_float, 0, 255).astype(np.uint8)

    # 참조 이미지를 셀카 크기로 리사이즈 → 가장 밝은 영역(종이의 ROI) 탐색
    ref_resized = cv2.resize(reference_img_bgr_orig, (w_selfie, h_selfie), interpolation=cv2.INTER_LINEAR)
    gray_ref = cv2.cvtColor(ref_resized, cv2.COLOR_BGR2GRAY)
    patch_radius = max(10, int(min(w_selfie, h_selfie) * 0.05)) // 2

    brightest_spot_center = (w_selfie // 2, h_selfie // 2)
    max_brightness_avg = -1
    min_row = patch_radius
    max_row = h_selfie - patch_radius - 1
    min_col = patch_radius
    max_col = w_selfie - patch_radius - 1

    if min_row < max_row and min_col < max_col:
        for r in range(min_row, max_row):
            for c in range(min_col, max_col):
                patch = gray_ref[
                    r - patch_radius : r + patch_radius + 1,
                    c - patch_radius : c + patch_radius + 1
                ]
                if patch.size == 0:
                    continue
                current_avg = np.mean(patch)
                if current_avg > max_brightness_avg:
                    max_brightness_avg = current_avg
                    brightest_spot_center = (c, r)

    print(f"ROI 결정을 위한 참조 종이의 가장 밝은 영역 중심 좌표 (x,y): {brightest_spot_center}, 평균 밝기: {max_brightness_avg:.2f}")

    # ROI 내 피부 추출
    estimated_skin_color_bgr_final = (128, 128, 128)
    roi_center_for_display = None
    roi_radius_for_display = 0

    fy, fx = brightest_spot_center[1], brightest_spot_center[0]
    if 0 <= fy < h_selfie and 0 <= fx < w_selfie and extracted_face_skin_mask[fy, fx] == 255:
        patch_half = 5
        x1 = max(0, fx - patch_half)
        y1 = max(0, fy - patch_half)
        x2 = min(w_selfie, fx + patch_half + 1)
        y2 = min(h_selfie, fy + patch_half + 1)
        patch_mask = np.zeros_like(extracted_face_skin_mask)
        cv2.rectangle(patch_mask, (x1, y1), (x2, y2), 255, -1)
        final_skin_extraction_mask = cv2.bitwise_and(extracted_face_skin_mask, patch_mask)
        roi_center_for_display = (fx, fy)
        roi_radius_for_display = patch_half + 2
        pixels_in_roi = corrected_selfie_uint8_full[final_skin_extraction_mask == 255]
        if pixels_in_roi.size > 0:
            estimated_skin_color_bgr_final = tuple(np.mean(pixels_in_roi, axis=0).astype(int))
        else:
            pixels_in_face = corrected_selfie_uint8_full[extracted_face_skin_mask == 255]
            if pixels_in_face.size > 0:
                estimated_skin_color_bgr_final = tuple(np.mean(pixels_in_face, axis=0).astype(int))
    else:
        pixels_in_face = corrected_selfie_uint8_full[extracted_face_skin_mask == 255]
        if pixels_in_face.size > 0:
            estimated_skin_color_bgr_final = tuple(np.mean(pixels_in_face, axis=0).astype(int))

    print(f"추정된 최종 피부색 (BGR): {estimated_skin_color_bgr_final}")
    return (
        estimated_skin_color_bgr_final,
        corrected_selfie_uint8_full,
        roi_center_for_display,
        roi_radius_for_display,
        reference_img_bgr_orig
    )


# --------------------------------------------
# 2) 결과 이미지 합성 함수
# --------------------------------------------
def create_and_save_result_image(
    original_selfie_bgr,
    ref_img_orig_bgr,
    corrected_selfie_bgr,
    estimated_skin_color_bgr,
    face_mask_for_contour,
    roi_center,
    roi_radius,
    output_path="./result/face_result.png",
    skin_patch_display_size=100
):
    """
    2단계 결과를 한 장의 이미지(2x2 그리드)로 합성하여 저장.
    좌상: 원본 셀카, 우상: 참조 종이, 좌하: 보정된 셀카+ROI / 얼굴 마스크 윤곽, 우하: 추정 피부색 팔레트
    """
    if original_selfie_bgr is None or corrected_selfie_bgr is None or estimated_skin_color_bgr is None:
        print("결과 이미지 생성: 필요한 이미지 데이터가 부족합니다.")
        return

    display_size = (256, 256)
    img1 = cv2.resize(cv2.cvtColor(original_selfie_bgr, cv2.COLOR_BGR2RGB), display_size)

    if ref_img_orig_bgr is not None:
        img2 = cv2.resize(cv2.cvtColor(ref_img_orig_bgr, cv2.COLOR_BGR2RGB), display_size)
    else:
        img2 = np.zeros((display_size[1], display_size[0], 3), dtype=np.uint8)

    corrected_display = corrected_selfie_bgr.copy()
    if roi_center and roi_radius > 0:
        cv2.circle(corrected_display, roi_center, roi_radius, (0, 255, 0), 2)
        cv2.circle(corrected_display, roi_center, 2, (0, 0, 255), -1)
    elif face_mask_for_contour is not None:
        contours, _ = cv2.findContours(face_mask_for_contour, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cv2.drawContours(corrected_display, contours, -1, (255, 0, 255), 2)

    img3 = cv2.resize(cv2.cvtColor(corrected_display, cv2.COLOR_BGR2RGB), display_size)
    skin_color_square_rgb = np.full(
        (skin_patch_display_size, skin_patch_display_size, 3),
        estimated_skin_color_bgr[::-1],  # BGR -> RGB
        dtype=np.uint8
    )
    img4 = cv2.resize(skin_color_square_rgb, display_size)

    top_row = np.hstack((img1, img2))
    bottom_row = np.hstack((img3, img4))
    combined = np.vstack((top_row, bottom_row))

    fig, ax = plt.subplots(figsize=(8, 8))
    ax.imshow(combined)
    fig_w, fig_h = combined.shape[1], combined.shape[0]
    ax.text(
        fig_w * 0.25, fig_h * 0.03, "Original Selfie", color="white",
        ha="center", va="center", bbox=dict(facecolor='black', alpha=0.5)
    )
    ax.text(
        fig_w * 0.75, fig_h * 0.03, "Reference Paper", color="white",
        ha="center", va="center", bbox=dict(facecolor='black', alpha=0.5)
    )
    ax.text(
        fig_w * 0.25, fig_h * 0.52, "Corrected Selfie + ROI", color="white",
        ha="center", va="center", bbox=dict(facecolor='black', alpha=0.5)
    )
    ax.text(
        fig_w * 0.75, fig_h * 0.52, f"Estimated Skin\nBGR: {estimated_skin_color_bgr}",
        color="white", ha="center", va="center", bbox=dict(facecolor='black', alpha=0.5)
    )
    ax.axis('off')
    plt.tight_layout()

    try:
        plt.savefig(output_path, dpi=150)
        print(f"결과 이미지가 '{output_path}'에 저장되었습니다.")
    except Exception as e:
        print(f"결과 이미지 저장 중 오류 발생: {e}")
    plt.close(fig)


# --------------------------------------------
# 3) 퍼스널 컬러 분류 함수
# --------------------------------------------
def classify_personal_color(estimated_skin_color_bgr):
    """
    4단계: 추정된 피부색(BGR)을 Lab 및 HSV 변환 후
    임계값에 따라 퍼스널 컬러 카테고리 결정.
    반환값:
      result: 문자열 (예: "Spring warm bright")
      color_values: 딕셔너리 ({"V_scaled_0_100":..., "S_scaled_0_1":..., "b_star_lab":...})
    """
    if estimated_skin_color_bgr is None:
        print("4단계: 분류할 추정 피부색이 없습니다.")
        return "오류: 피부색 추정 필요", {}

    print("\n--- 4단계: 퍼스널 컬러 분류 ---")
    bgr_np = np.uint8([[estimated_skin_color_bgr]])  # shape (1,1,3)
    lab_np = cv2.cvtColor(bgr_np, cv2.COLOR_BGR2LAB)
    b_star = float(lab_np[0][0][2])

    hsv_np = cv2.cvtColor(bgr_np, cv2.COLOR_BGR2HSV)
    s_hsv = float(hsv_np[0][0][1])
    v_hsv = float(hsv_np[0][0][2])

    v_scaled = v_hsv / 2.55       # 0-100 범위
    s_scaled = s_hsv / 255.0      # 0-1 범위

    color_values = {
        "V_scaled_0_100": v_scaled,
        "S_scaled_0_1": s_scaled,
        "b_star_lab": b_star
    }
    print(f"변환된 값: V={v_scaled:.2f}, S={s_scaled:.2f}, b*={b_star:.2f}")

    # 임계값 (예시값)
    v_th, b_star_th, s_th = 65.20, 18.50, 0.33
    result = "분류되지 않음"

    if v_scaled >= v_th:
        if b_star >= b_star_th:
            result = "Spring warm bright" if s_scaled >= s_th else "Spring warm light"
        else:
            result = "Winter cool bright" if s_scaled >= s_th else "Summer cool light"
    else:
        if b_star >= b_star_th:
            result = "Autumn warm deep" if s_scaled >= s_th else "Autumn warm mute"
        else:
            result = "Winter cool deep" if s_scaled >= s_th else "Summer cool mute"

    return result, color_values


# --------------------------------------------
# 4) 옷 색상 단순 클러스터링 & 시각화 (단계 5 일반 버전)
# --------------------------------------------
def get_dominant_colors_from_mask(image_bgr, mask, num_colors=5):
    """
    주어진 이진 마스크(mask) 영역에서 K-Means를 사용해
    num_colors개의 주된 BGR 색상을 추출.
    반환: [[B, G, R], ...] (int)
    """
    pixels_bgr = image_bgr[mask == 255]
    if len(pixels_bgr) < num_colors:
        print(
            f"마스크된 영역의 픽셀 수({len(pixels_bgr)})가 요청된 색상 수({num_colors})보다 적습니다."
        )
        if len(pixels_bgr) == 0:
            return []
        num_colors = len(pixels_bgr)
        print(f"추출할 색상 수를 {num_colors}로 조정합니다.")
    if num_colors == 0:
        return []

    kmeans = KMeans(n_clusters=num_colors, random_state=42, n_init='auto')
    kmeans.fit(pixels_bgr)

    centers_bgr = kmeans.cluster_centers_.astype(int)
    counts = np.bincount(kmeans.labels_)
    sorted_idx = np.argsort(-counts)
    dominant_colors = centers_bgr[sorted_idx].tolist()
    return dominant_colors


def display_clothes_analysis(
    image_for_contour_display_bgr,
    clothes_mask_display,
    dominant_colors_bgr_list,
    image_with_mask_applied,
    output_path="./result/clothes_result.png"
):
    """
    1) 보정된 셀카+옷 컨투어
    2) 마스크 적용된 옷 영역
    3) 주요 색상 팔레트
    결과 이미지를 하나의 그림으로 합성하여 저장.
    """
    num_colors = len(dominant_colors_bgr_list)
    num_subplots = 2 if num_colors == 0 else 3

    fig_width = num_subplots * 4
    fig_height = 5

    fig, axes = plt.subplots(1, num_subplots, figsize=(fig_width, fig_height))
    if num_subplots == 1:
        axes = [axes]

    # 1) 보정된 셀카 + 옷 컨투어
    img1 = image_for_contour_display_bgr.copy()
    contours, _ = cv2.findContours(clothes_mask_display, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(img1, contours, -1, (0, 255, 0), 2)
    axes[0].imshow(cv2.cvtColor(img1, cv2.COLOR_BGR2RGB))
    axes[0].set_title("Corrected Selfie + Clothes Contour")
    axes[0].axis('off')

    # 2) 마스크 적용된 옷 영역
    axes[1].imshow(cv2.cvtColor(image_with_mask_applied, cv2.COLOR_BGR2RGB))
    axes[1].set_title("Extracted Clothes (from Corrected)")
    axes[1].axis('off')

    # 3) 주요 색상 팔레트
    if num_colors > 0:
        palette_h = 100
        bar_w = 100
        palette_img = np.zeros((palette_h, bar_w * num_colors, 3), dtype=np.uint8)
        for i, color_bgr in enumerate(dominant_colors_bgr_list):
            start_x = i * bar_w
            end_x = (i + 1) * bar_w
            palette_img[:, start_x:end_x] = color_bgr

        axes[2].imshow(cv2.cvtColor(palette_img, cv2.COLOR_BGR2RGB))
        axes[2].set_title(f"Top {num_colors} Dominant Colors")
        axes[2].axis('off')
        for i, color_bgr in enumerate(dominant_colors_bgr_list):
            axes[2].text(
                i * bar_w + bar_w / 2, palette_h + 15,
                f"{color_bgr}", ha='center', va='bottom', fontsize=8
            )

    plt.tight_layout(pad=2.0)
    if output_path:
        try:
            plt.savefig(output_path, dpi=150, bbox_inches='tight')
            print(f"옷 색상 분석 결과 이미지가 '{output_path}'에 저장되었습니다.")
        except Exception as e:
            print(f"옷 색상 분석 결과 이미지 저장 중 오류: {e}")
    plt.close(fig)


# --------------------------------------------
# 5) 옷 색상 분석 (Elbow Method + 비율) 및 시각화
# --------------------------------------------
def get_elbow(k_vals, inertias):
    """
    Elbow method를 사용하여 inertias 리스트에서
    각 k_vals에 대한 최적 k 값을 찾는다.
    (두 끝점 직선에서 가장 먼 점)
    """
    if not k_vals or not inertias or len(k_vals) <= 1 or len(inertias) <= 1:
        return k_vals[0] if k_vals else 2  # 기본값

    point1 = np.array([k_vals[0], inertias[0]])
    point2 = np.array([k_vals[-1], inertias[-1]])

    distances = []
    for i in range(len(k_vals)):
        point_i = np.array([k_vals[i], inertias[i]])
        numerator = abs(
            (point2[1] - point1[1]) * point_i[0]
            - (point2[0] - point1[0]) * point_i[1]
            + point2[0] * point1[1]
            - point2[1] * point1[0]
        )
        denominator = np.sqrt(np.sum((point2 - point1) ** 2))
        if denominator == 0:
            dist = np.sqrt(np.sum((point_i - point1) ** 2))
        else:
            dist = numerator / denominator
        distances.append(dist)

    return k_vals[np.argmax(distances)]


def rgb_float_to_int(rgb_float_array):
    """
    0-1 범위 RGB float 배열을 0-255 범위 int 튜플로 변환
    """
    return tuple(np.clip(np.round(np.array(rgb_float_array) * 255), 0, 255).astype(int))


def bgr_int_to_hsl(bgr_int):
    """
    0-255 BGR int 튜플/리스트를 HSL (H:0-360, S:0-100, L:0-100) 튜플로 변환
    """
    b, g, r = np.array(bgr_int) / 255.0
    h, l, s = rgb_to_hls(r, g, b)
    return (float(round(h * 360, 1)), float(round(l * 100, 1)), float(round(s * 100, 1)))


def get_weighted_dominant_color(colors_bgr, sizes_ratio, threshold_ratio=0.5):
    """
    주요 색상(colors_bgr)과 그 비율(sizes_ratio)을 기반으로
    누적 비율(threshold_ratio) 이상이 될 때까지 색상을 선택 → 가중 평균 계산
    """
    colors_np = np.array(colors_bgr, dtype=np.float32)
    sizes_np = np.array(sizes_ratio)

    sorted_idx = np.argsort(sizes_np)[::-1]
    cumulative = 0
    sel_colors = []
    sel_sizes = []
    for idx in sorted_idx:
        sel_colors.append(colors_np[idx])
        sel_sizes.append(sizes_np[idx])
        cumulative += sizes_np[idx]
        if cumulative >= threshold_ratio:
            break

    if not sel_colors:
        return (0, 0, 0)

    sel_colors_np = np.array(sel_colors)
    sel_sizes_np = np.array(sel_sizes)
    weights = sel_sizes_np / sel_sizes_np.sum()
    weighted_color = np.average(sel_colors_np, axis=0, weights=weights)
    return tuple(np.round(weighted_color).astype(int))


def get_dominant_colors_with_elbow_and_ratio(
    image_bgr, mask, k_values_range=(2, 8), max_samples_for_elbow=5000
):
    """
    1) 마스크된 영역에서 픽셀 추출
    2) Elbow method로 최적 k 찾기 (k_values_range 범위)
    3) K-Means (best_k) 수행 → centers, 비율(counts/전체)
    4) 비율 내림차순 정렬하여 (best_k, [colors], [ratios]) 반환
    """
    pixels_bgr = image_bgr[mask == 255]
    if len(pixels_bgr) < min(k_values_range):
        print(
            f"마스크된 영역의 픽셀 수({len(pixels_bgr)})가 너무 적어 색상 분석이 어렵습니다."
        )
        if not pixels_bgr.any():
            return None, [], []
        unique_colors, counts = np.unique(pixels_bgr, axis=0, return_counts=True)
        most_freq = unique_colors[np.argmax(counts)]
        return 1, [most_freq.tolist()], [1.0]

    # Elbow용 샘플링
    if len(pixels_bgr) > max_samples_for_elbow:
        sample_pixels = pixels_bgr[np.random.choice(len(pixels_bgr), max_samples_for_elbow, replace=False)]
    else:
        sample_pixels = pixels_bgr

    k_vals = list(range(
        min(k_values_range),
        min(max(k_values_range) + 1, len(np.unique(sample_pixels, axis=0)))
    ))
    if not k_vals or k_vals[-1] < min(k_values_range):
        print("Elbow method를 위한 유효 k값 범위 설정 불가. 기본 k=3 사용.")
        best_k = 3
    else:
        print(f"Elbow method 실행 (k 범위: {k_vals})...")
        inertias = []
        for k_try in k_vals:
            try:
                km = KMeans(n_clusters=k_try, random_state=0, n_init='auto', max_iter=100).fit(sample_pixels)
                inertias.append(km.inertia_)
            except ValueError:
                print(f"k={k_try}에 대한 KMeans 실행 오류. 해당 k값 건너뜀.")
                inertias.append(inertias[-1] if inertias else np.inf)
                k_vals.remove(k_try)

        if not k_vals or len(k_vals) <= 1:
            best_k = k_vals[0] if k_vals else 3
        else:
            best_k = get_elbow(k_vals, inertias)
        print(f"Elbow method로 결정된 최적 k: {best_k}")

    # 최종 KMeans 수행
    if len(pixels_bgr) < best_k:
        print(
            f"최종 KMeans를 위한 픽셀 수({len(pixels_bgr)})가 best_k({best_k})보다 작습니다. K를 조정합니다."
        )
        best_k = len(pixels_bgr)
        if best_k == 0:
            return None, [], []

    kmeans = KMeans(n_clusters=best_k, random_state=0, n_init='auto', max_iter=200).fit(pixels_bgr)
    counts = np.bincount(kmeans.labels_)
    centers_bgr = kmeans.cluster_centers_.astype(int)

    ratios = counts / counts.sum()
    sorted_idx = np.argsort(ratios)[::-1]
    sorted_colors = centers_bgr[sorted_idx].tolist()
    sorted_ratios = ratios[sorted_idx].tolist()

    return best_k, sorted_colors, sorted_ratios


def display_clothes_analysis_with_ratio(
    image_for_contour_display_bgr,
    clothes_mask_display,
    best_k_val,
    dominant_colors_bgr_list,
    color_sizes_ratio_list,
    representative_color_bgr,
    output_path="./result/clothes_result.png"
):
    """
    1) 보정된 셀카+옷 컨투어
    2) 파이 차트로 주요 색상 비율 (BGR → RGB 정규화)
    3) 대표 색상(HSL) 표시
    """
    num_colors = len(dominant_colors_bgr_list)

    fig, axes = plt.subplots(1, 3, figsize=(15, 6))

    # 1) 보정된 셀카 + 옷 컨투어
    img1 = image_for_contour_display_bgr.copy()
    contours, _ = cv2.findContours(clothes_mask_display, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(img1, contours, -1, (0, 255, 0), 2)
    axes[0].imshow(cv2.cvtColor(img1, cv2.COLOR_BGR2RGB))
    axes[0].set_title("Corrected Selfie + Clothes Contour")
    axes[0].axis('off')

    # 2) 주요 색상 비율 파이 차트
    if num_colors > 0 and sum(color_sizes_ratio_list) > 0:
        pie_colors = [np.array(c[::-1]) / 255.0 for c in dominant_colors_bgr_list]
        labels = [f"{dominant_colors_bgr_list[i]}\n({color_sizes_ratio_list[i]*100:.1f}%)"
                  for i in range(num_colors)]

        wedges, texts, autotexts = axes[1].pie(
            color_sizes_ratio_list,
            colors=pie_colors,
            startangle=90,
            autopct='%1.1f%%',
            wedgeprops={'edgecolor': 'black'}
        )
        axes[1].set_title(f"Dominant Colors (k={best_k_val if best_k_val else 'N/A'})")
        axes[1].axis('equal')

        legend_labels = [
            f"BGR: {dominant_colors_bgr_list[i]} ({color_sizes_ratio_list[i]*100:.1f}%)"
            for i in range(num_colors)
        ]
        axes[1].legend(
            handles=[plt.Rectangle((0,0),1,1, color=pie_colors[i]) for i in range(num_colors)],
            labels=legend_labels,
            title="Colors (BGR & %)",
            loc="center left",
            bbox_to_anchor=(1, 0, 0.5, 1),
            fontsize='small'
        )
    else:
        axes[1].text(0.5, 0.5, "No dominant colors found\nor ratios are zero.", ha='center', va='center')
        axes[1].set_title("Dominant Colors")
        axes[1].axis('off')

    # 3) 대표 색상 + HSL 값
    rep_rgb = np.array(representative_color_bgr[::-1]) / 255.0
    hsl_val = bgr_int_to_hsl(representative_color_bgr)

    axes[2].imshow([[rep_rgb]])
    title_str = (
        f"Representative Color\n"
        f"BGR: {representative_color_bgr}\n"
        f"HSL: (H:{hsl_val[0]:.1f}, L:{hsl_val[1]:.1f}, S:{hsl_val[2]:.1f})"
    )
    axes[2].set_title(title_str)
    axes[2].axis('off')

    plt.tight_layout(rect=[0, 0, 0.80, 1])
    if output_path:
        try:
            plt.savefig(output_path, dpi=150, bbox_inches='tight')
            print(f"옷 색상 비율 분석 결과 이미지가 '{output_path}'에 저장되었습니다.")
        except Exception as e:
            print(f"옷 색상 비율 분석 결과 이미지 저장 중 오류: {e}")
    plt.close(fig)