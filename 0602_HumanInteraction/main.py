# main.py

import cv2
import numpy as np
import os

import colorsys
from clothes_personal_color import classify_tone_by_hsv, tone_features

from utils import (
    get_face_skin_mask,
    find_paper_contour_and_mask_refined,
    extract_clothes_mask
)
from analysis import (
    estimate_true_skin_color,
    create_and_save_result_image,
    classify_personal_color,
    get_dominant_colors_from_mask,
    display_clothes_analysis,
    get_dominant_colors_with_elbow_and_ratio,
    display_clothes_analysis_with_ratio,
    bgr_int_to_hsl
)

def main():
    # ─────────────────────────────────────────────────────────────
    # 1) 기본 설정
    # ─────────────────────────────────────────────────────────────
    base_dir = "."  # 프로젝트 루트 폴더
    INPUT_SELFIE_PATH = os.path.join(base_dir, "./input/input_face.jpeg")
    GREEN_PAPER_PATH   = os.path.join(base_dir, "./input/input_paper.jpeg")

    # ─────────────────────────────────────────────────────────────
    # 2) 1단계: 얼굴 피부 영역 추출
    # ─────────────────────────────────────────────────────────────
    print(f"--- 1단계: 얼굴 피부 영역 추출 시작 ({INPUT_SELFIE_PATH}) ---")
    selfie_img_bgr = cv2.imread(INPUT_SELFIE_PATH)
    if selfie_img_bgr is None:
        raise FileNotFoundError(f"오류: 입력 셀카 이미지를 찾을 수 없습니다: {INPUT_SELFIE_PATH}")

    extracted_face_skin_mask, face_contour = get_face_skin_mask(selfie_img_bgr)
    if extracted_face_skin_mask is None:
        raise ValueError("1단계: 얼굴 피부 영역 추출 실패.")

    # ─────────────────────────────────────────────────────────────
    # 3) 2단계: 퍼스널 컬러 보정 및 피부색 추정
    # ─────────────────────────────────────────────────────────────
    target_color_ref_bgr = (169, 176, 141)
    paper_color_lower_bgr = np.array([20, 120, 20])
    paper_color_upper_bgr = np.array([180, 255, 180])

    estimated_skin_color_bgr, corrected_selfie, roi_center, roi_radius, ref_img_orig = (
        estimate_true_skin_color(
            selfie_img_bgr=selfie_img_bgr,
            extracted_face_skin_mask=extracted_face_skin_mask,
            reference_img_path=GREEN_PAPER_PATH,
            target_color_ref_bgr=target_color_ref_bgr,
            paper_color_lower_bgr=paper_color_lower_bgr,
            paper_color_upper_bgr=paper_color_upper_bgr,
            min_paper_area_ratio_for_mask=0.03,
            contour_approx_epsilon_ratio_for_mask=0.025
        )
    )

    if estimated_skin_color_bgr is None:
        print("2단계에서 피부색 추정에 실패했습니다.")
    else:
        print(f"2단계 완료. 추정된 본연 피부색 (BGR): {estimated_skin_color_bgr}")
        # 결과 이미지 생성 및 저장 (result.png)
        create_and_save_result_image(
            original_selfie_bgr=selfie_img_bgr,
            ref_img_orig_bgr=ref_img_orig,
            corrected_selfie_bgr=corrected_selfie,
            estimated_skin_color_bgr=estimated_skin_color_bgr,
            face_mask_for_contour=extracted_face_skin_mask,
            roi_center=roi_center,
            roi_radius=roi_radius,
            output_path=os.path.join(base_dir, "./result/face_result.png")
        )

    # ─────────────────────────────────────────────────────────────
    # 4) 4단계: 퍼스널 컬러 분류
    # ─────────────────────────────────────────────────────────────
    print("\n--- 4단계: 퍼스널 컬러 분류 시작 ---")
    pc_result, pc_values = classify_personal_color(estimated_skin_color_bgr)
    print(f"퍼스널 컬러 분류 결과: {pc_result}")
    print(f"사용된 값들: {pc_values}")

    # ─────────────────────────────────────────────────────────────
    # 5) 5단계: 옷 색상 추출 및 기본 클러스터링
    # ─────────────────────────────────────────────────────────────
    print("\n--- 5단계: 옷 색상 추출 및 클러스터링 (단순 버전) ---")
    if estimated_skin_color_bgr is not None and corrected_selfie is not None:
        input_for_clothes = corrected_selfie.copy()
        print("1) 옷 마스크 추출 시작 (입력: 보정된 셀카)...")
        clothes_mask, img_with_clothes = extract_clothes_mask(input_for_clothes)

        if clothes_mask is not None and np.any(clothes_mask):
            print("옷 마스크 추출 성공.")
            num_colors = 3
            print(f"2) {num_colors}개의 주요 옷 색상 추출 시작...")
            dom_colors = get_dominant_colors_from_mask(input_for_clothes, clothes_mask, num_colors)

            if dom_colors:
                print(f"추출된 주요 옷 색상 (BGR): {dom_colors}")
                print("3) 옷 색상 분석 결과 시각화 시작...")
                output_img_path = os.path.join(base_dir, "./result/clothes_result.png")
                display_clothes_analysis(
                    image_for_contour_display_bgr=input_for_clothes,
                    clothes_mask_display=clothes_mask,
                    dominant_colors_bgr_list=dom_colors,
                    image_with_mask_applied=img_with_clothes,
                    output_path=output_img_path
                )
            else:
                print("옷에서 주요 색상을 추출하지 못했습니다. 마스크만 시각화합니다.")
                output_mask_only = os.path.join(base_dir, "./result/clothes_result.png")
                display_clothes_analysis(
                    image_for_contour_display_bgr=input_for_clothes,
                    clothes_mask_display=clothes_mask,
                    dominant_colors_bgr_list=[],
                    image_with_mask_applied=img_with_clothes,
                    output_path=output_mask_only
                )
        else:
            print("옷 마스크를 추출하지 못했습니다. 단계 5를 완료할 수 없습니다.")
    else:
        print("단계 5 실행 불가: 보정된 셀카 또는 피부색 추정 결과가 없습니다.")

    # ─────────────────────────────────────────────────────────────
    # 6) 5단계 확장판: Elbow Method 기반 옷 색상 비율 분석
    # ─────────────────────────────────────────────────────────────
    print("\n--- [단계 5 확장판] 옷 색상 비율 분석 시작 ---")
    if estimated_skin_color_bgr is not None and corrected_selfie is not None:
        input_for_clothes = corrected_selfie.copy()
        print("1) 옷 마스크 추출 시작 (입력: 보정된 셀카)...")
        clothes_mask, img_with_clothes = extract_clothes_mask(input_for_clothes)

        if clothes_mask is not None and np.any(clothes_mask):
            print("옷 마스크 추출 성공.")
            print("2) Elbow method 및 K-Means 색상·비율 추출 시작...")
            best_k, dom_colors_elbow, dom_ratios = get_dominant_colors_with_elbow_and_ratio(
                image_bgr=input_for_clothes,
                mask=clothes_mask,
                k_values_range=(2, 6),
                max_samples_for_elbow=3000
            )
            if dom_colors_elbow and dom_ratios:
                print(f"추출된 주요 옷 색상 (BGR): {dom_colors_elbow}")
                print(f"각 색상 비율: {[f'{r*100:.1f}%' for r in dom_ratios]}")

                # 대표 색상 결정 (가장 비율 높은 색상)
                rep_color = dom_colors_elbow[0] if dom_colors_elbow else (0, 0, 0)
                print(f"대표 옷 색상 (BGR): {rep_color}")
                rep_color_hsl = tuple(round(x, 1) for x in bgr_int_to_hsl(rep_color))
                print(f"대표 옷 색상 (HSL): H={rep_color_hsl[0]}, S={rep_color_hsl[2]}, L={rep_color_hsl[1]}")

                # BGR -> HSV (raw) 변환 및 퍼스널컬러 톤 분류
                b_clr, g_clr, r_clr = rep_color
                h_norm, s_norm, v_norm = colorsys.rgb_to_hsv(r_clr/255.0, g_clr/255.0, b_clr/255.0)
                input_h = h_norm * 360.0
                input_s = s_norm * 100.0
                input_v = v_norm * 100.0
                predicted_tone, tone_distance = classify_tone_by_hsv((input_h, input_s, input_v), tone_features)
                print(f"Input HSV (raw): ({input_h:.1f}, {input_s:.1f}, {input_v:.1f})")
                print(f"Predicted personal color tone: {predicted_tone} (distance: {tone_distance:.4f})")

                print("3) 옷 색상 비율 분석 결과 시각화 시작...")
                ratio_output = os.path.join(base_dir, "./result/clothes_result.png")
                display_clothes_analysis_with_ratio(
                    image_for_contour_display_bgr=input_for_clothes,
                    clothes_mask_display=clothes_mask,
                    best_k_val=best_k,
                    dominant_colors_bgr_list=dom_colors_elbow,
                    color_sizes_ratio_list=dom_ratios,
                    representative_color_bgr=rep_color,
                    output_path=ratio_output
                )
            else:
                print("옷에서 주요 색상 또는 비율을 추출하지 못했습니다.")
                mask_only_ratio = os.path.join(base_dir, "./result/clothes_result.png")
                # 실패 시에도 마스크만 시각화
                fig, ax = plt.subplots(figsize=(5, 5))
                ax.imshow(cv2.cvtColor(img_with_clothes, cv2.COLOR_BGR2RGB))
                ax.set_title("Extracted Clothes Region (Color Analysis Failed)")
                ax.axis('off')
                plt.tight_layout()
                plt.savefig(mask_only_ratio, dpi=150)
                print(f"옷 마스크 이미지가 '{mask_only_ratio}'에 저장되었습니다.")
                plt.close(fig)
        else:
            print("옷 마스크를 추출하지 못했습니다. 확장판 5단계를 완료할 수 없습니다.")
    else:
        print("확장판 5단계 실행 불가: 보정된 셀카 또는 피부색 추정 결과가 없습니다.")

    print("\n--- 전체 파이프라인 완료 ---")


if __name__ == "__main__":
    main()