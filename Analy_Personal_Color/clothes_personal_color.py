# clothes_personal_color.py

import colorsys
import math
import numpy as np

# list.py에서 계절별 CMYK 리스트를 가져옵니다.
from list import spring_list, summer_list, autumn_list, winter_list

# -----------------------------------------------------------------------------
# 1) CMYK → RGB 변환 함수 (list.py와 동일)
# -----------------------------------------------------------------------------
def cmyk_to_rgb(c, m, y, k):
    c /= 100.0
    m /= 100.0
    y /= 100.0
    k /= 100.0
    r = 255 * (1 - c) * (1 - k)
    g = 255 * (1 - m) * (1 - k)
    b = 255 * (1 - y) * (1 - k)
    return (round(r), round(g), round(b))


# -----------------------------------------------------------------------------
# 2) RGB → HSV(0~1) 정규화 함수
#   colorsys.rgb_to_hsv은 입력을 0~1 범위로 받기에, 0~255 값을 0~1로 정규화
# -----------------------------------------------------------------------------
def rgb_to_hsv_normalized(r, g, b):
    r_norm, g_norm, b_norm = r / 255.0, g / 255.0, b / 255.0

    maxc = max(r_norm, g_norm, b_norm)
    minc = min(r_norm, g_norm, b_norm)
    if maxc == 0:
        return (0.0, 0.0, 0.0)
    return colorsys.rgb_to_hsv(r_norm, g_norm, b_norm)  # 결과: (h:0~1, s:0~1, v:0~1)


# -----------------------------------------------------------------------------
# 3) 계절별 리스트에서 HSV 특징(평균 H, S, V)을 뽑아주는 함수
# -----------------------------------------------------------------------------
def extract_tone_features(color_list):
    """
    color_list: list of dict, 각 dict에 "c","m","y","k" 키가 있어야 함.
    반환: {"avg_h":..., "avg_s":..., "avg_v":..., "hsvs": np.ndarray([...])}
    """
    hsvs = []
    for entry in color_list:
        # list.py에서 CMYK→RGB가 미리 적용되어 있지 않다면, 여기서 변환
        rgb = cmyk_to_rgb(entry["c"], entry["m"], entry["y"], entry["k"])
        hsv = rgb_to_hsv_normalized(*rgb)
        hsvs.append(hsv)

    hsvs = np.array(hsvs)  # shape (N, 3), 값 범위는 모두 0~1
    if hsvs.size == 0:
        return None

    # 원형 평균(Hue) 계산
    # Hue는 0~1 범위이므로, 각도를 0~2π로 변환해서 원형 평균 후 다시 0~1로
    hues = hsvs[:, 0] * (2 * math.pi)  # 라디안
    avg_cos = np.mean(np.cos(hues))
    avg_sin = np.mean(np.sin(hues))
    avg_hue_rad = math.atan2(avg_sin, avg_cos)
    if avg_hue_rad < 0:
        avg_hue_rad += 2 * math.pi
    avg_h = avg_hue_rad / (2 * math.pi)

    # S, V는 산술 평균
    avg_s = float(np.mean(hsvs[:, 1]))
    avg_v = float(np.mean(hsvs[:, 2]))

    return {
        "avg_h": avg_h,
        "avg_s": avg_s,
        "avg_v": avg_v,
        "hsvs": hsvs
    }


# -----------------------------------------------------------------------------
# 4) 원형 Hue 거리 계산 함수
# -----------------------------------------------------------------------------
def circular_hue_distance(h1, h2):
    """
    h1, h2: 0~1 범위 Hue
    두 Hue 사이의 최소 원형 거리를 반환 (0~0.5 최대)
    """
    diff = abs(h1 - h2)
    return min(diff, 1 - diff)


# -----------------------------------------------------------------------------
# 5) HSV 특징 벡터 간 거리 계산 함수
# -----------------------------------------------------------------------------
def hsv_feature_distance(hsv1, hsv2, w_h=1.0, w_s=1.0, w_v=1.0):
    """
    hsv1, hsv2: (h, s, v), 각각 0~1 범위
    가중치 w_h, w_s, w_v를 이용해 유클리드 거리 계산
    """
    dh = circular_hue_distance(hsv1[0], hsv2[0])
    ds = abs(hsv1[1] - hsv2[1])
    dv = abs(hsv1[2] - hsv2[2])
    return math.sqrt((w_h * dh) ** 2 + (w_s * ds) ** 2 + (w_v * dv) ** 2)


# -----------------------------------------------------------------------------
# 6) 입력 HSV(0~360, 0~100, 0~100)를 내부 0~1 범위로 정규화
# -----------------------------------------------------------------------------
def normalize_hsv(input_hsv):
    """
    input_hsv: (H_raw, S_raw, V_raw)
      H_raw: 0~360   → 0~1 로
      S_raw: 0~100   → 0~1 로
      V_raw: 0~100   → 0~1 로
    """
    h, s, v = input_hsv
    if h > 1:
        h = h / 360.0
    if s > 1:
        s = s / 100.0
    if v > 1:
        v = v / 100.0
    return (h, s, v)


# -----------------------------------------------------------------------------
# 7) 입력 HSV값을 토대로 가장 가까운 퍼스널 컬러 톤(계절)을 찾는 함수
# -----------------------------------------------------------------------------
def classify_tone_by_hsv(input_hsv_raw, tone_features_dict):
    """
    input_hsv_raw: (H_raw, S_raw, V_raw), 각 값은 H:0~360, S/V:0~100
    tone_features_dict: {"spring": {...}, "summer": {...}, ...}
      각 value는 extract_tone_features()로 생성된 dict
    반환: (best_tone_name, best_distance)
    """
    input_hsv = normalize_hsv(input_hsv_raw)  # (h:0~1, s:0~1, v:0~1)

    best_tone = None
    best_distance = float("inf")

    for tone_name, features in tone_features_dict.items():
        avg_hsv = (features["avg_h"], features["avg_s"], features["avg_v"])
        dist = hsv_feature_distance(input_hsv, avg_hsv)
        # 디버깅 로그(원치 않으면 주석 처리 가능)
        # print(f"{tone_name} distance: {dist:.4f}")
        if dist < best_distance:
            best_distance = dist
            best_tone = tone_name

    return best_tone, best_distance


# -----------------------------------------------------------------------------
# 8) 모듈 로드 시, 미리 계절별 tone_features를 한 번 계산해두기
# -----------------------------------------------------------------------------
spring_features = extract_tone_features(spring_list)
summer_features = extract_tone_features(summer_list)
autumn_features = extract_tone_features(autumn_list)
winter_features = extract_tone_features(winter_list)

tone_features = {
    "Spring": spring_features,
    "Summer": summer_features,
    "Autumn": autumn_features,
    "Winter": winter_features
}