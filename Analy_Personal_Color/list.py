import matplotlib.pyplot as plt

def cmyk_to_rgb(c, m, y, k):
    # 정규화
    c /= 100
    m /= 100
    y /= 100
    k /= 100
    r = 255 * (1 - c) * (1 - k)
    g = 255 * (1 - m) * (1 - k)
    b = 255 * (1 - y) * (1 - k)
    return round(r), round(g), round(b)

# ΔE(CIELAB) 거리 함수
def delta_e_distance(rgb1, rgb2):
    color1 = sRGBColor(rgb1[0]/255, rgb1[1]/255, rgb1[2]/255)
    color2 = sRGBColor(rgb2[0]/255, rgb2[1]/255, rgb2[2]/255)
    lab1 = convert_color(color1, LabColor)
    lab2 = convert_color(color2, LabColor)
    return delta_e_cie2000(lab1, lab2)


# 퍼스널컬러별 색상 데이터셋 정리

spring_list = [
    {"name": "Powder Yellow", "c": 0, "m": 4, "y": 38, "k": 0, "season": "spring"},
    {"name": "Nude Porcelain", "c": 3, "m": 18, "y": 24, "k": 0, "season": "spring"},
    {"name": "Tropical Lemon", "c": 23, "m": 5, "y": 57, "k": 0, "season": "spring"},
    {"name": "Vanilla Ice", "c": 6, "m": 21, "y": 36, "k": 0, "season": "spring"},
    {"name": "Peach Toffee", "c": 0, "m": 24, "y": 30, "k": 0, "season": "spring"},
    {"name": "Orange Carmine", "c": 18, "m": 86, "y": 62, "k": 0, "season": "spring"},
    {"name": "Baby Peach", "c": 0, "m": 32, "y": 20, "k": 0, "season": "spring"},
    {"name": "Cardamom Custard", "c": 9, "m": 16, "y": 47, "k": 0, "season": "spring"},
    {"name": "Brown Umber", "c": 55, "m": 67, "y": 70, "k": 31, "season": "spring"},
    {"name": "Lemon Grass", "c": 28, "m": 0, "y": 72, "k": 0, "season": "spring"},
    {"name": "Azure Sky", "c": 66, "m": 12, "y": 0, "k": 0, "season": "spring"},
    {"name": "Opera Purple", "c": 18, "m": 51, "y": 8, "k": 0, "season": "spring"},
    {"name": "Lime Green", "c": 18, "m": 7, "y": 67, "k": 0, "season": "spring"},
    {"name": "Forest Mystery", "c": 45, "m": 20, "y": 100, "k": 3, "season": "spring"},
    {"name": "Desert Nude", "c": 8, "m": 28, "y": 40, "k": 0, "season": "spring"},
    {"name": "Fade Tangerine", "c": 0, "m": 56, "y": 84, "k": 0, "season": "spring"},
    {"name": "Peach Love", "c": 0, "m": 40, "y": 33, "k": 0, "season": "spring"},
    {"name": "Peace Rose", "c": 0, "m": 65, "y": 35, "k": 0, "season": "spring"},
    {"name": "Aurora Yellow", "c": 0, "m": 9, "y": 85, "k": 0, "season": "spring"},
    {"name": "Brick Rose", "c": 6, "m": 59, "y": 50, "k": 0, "season": "spring"},
    {"name": "Olive Tawny", "c": 17, "m": 33, "y": 47, "k": 0, "season": "spring"},
    {"name": "Crimson Queen", "c": 0, "m": 85, "y": 91, "k": 0, "season": "spring"},
    {"name": "Poppy Red", "c": 10, "m": 100, "y": 100, "k": 0, "season": "spring"},
    {"name": "Lime Clover", "c": 61, "m": 4, "y": 89, "k": 0, "season": "spring"},
    {"name": "Teal Blue", "c": 78, "m": 7, "y": 37, "k": 0, "season": "spring"},
    {"name": "Golden Tawny", "c": 15, "m": 31, "y": 45, "k": 0, "season": "spring"},
    {"name": "Yellowish Brown", "c": 30, "m": 57, "y": 86, "k": 12, "season": "spring"},
    {"name": "Apricot Sand", "c": 0, "m": 25, "y": 38, "k": 0, "season": "spring"},
    {"name": "Rose Skin", "c": 0, "m": 31, "y": 33, "k": 0, "season": "spring"},
    {"name": "Brick Brown", "c": 36, "m": 69, "y": 90, "k": 25, "season": "spring"},
    {"name": "Cherry Pink", "c": 8, "m":84, "y": 46, "k": 0, "season": "spring"},
    {"name": "Cashew Nut", "c": 24, "m": 39, "y": 55, "k": 0, "season": "spring"},
    {"name": "Almond Ocher", "c": 12, "m": 30, "y": 45, "k": 0, "season": "spring"},
    {"name": "Birch Ivory", "c": 3, "m": 17, "y": 27, "k": 0, "season": "spring"},
    {"name": "Sand Egg", "c": 4, "m": 16, "y": 25, "k": 0, "season": "spring"},
    {"name": "Crumby Nude", "c": 5, "m": 22, "y": 35, "k": 0, "season": "spring"},
    {"name": "Beige Ocher", "c": 1, "m": 15, "y": 25, "k": 0, "season": "spring"},
    {"name": "Flame Echo", "c": 0, "m": 71, "y": 68, "k": 0, "season": "spring"},
    {"name": "Mocha Khaki", "c": 56, "m": 55, "y": 78, "k": 30, "season": "spring"},
    {"name": "Carob Brown", "c": 50, "m": 69, "y": 75, "k": 30, "season": "spring"},
    {"name": "Crumby Honey", "c": 15, "m": 33, "y": 45, "k": 0, "season": "spring"},
    {"name": "Apricot Peach", "c": 0, "m": 23, "y": 30, "k": 0, "season": "spring"}
]

summer_list = [
    {"name": "Smooth Purple", "c": 15, "m": 35, "y": 15, "k": 0, "season": "summer"},
    {"name": "Milky Pink", "c": 0, "m": 26, "y": 12, "k": 0, "season": "summer"},
    {"name": "Still Sky", "c": 26, "m": 6, "y": 6, "k": 0, "season": "summer"},
    {"name": "Gloomy Blue", "c": 50, "m": 30, "y": 5, "k": 0, "season": "summer"},
    {"name": "Powder Mint", "c": 24, "m": 3, "y": 6, "k": 0, "season": "summer"},
    {"name": "Cupid Blossom", "c": 0, "m": 46, "y": 18, "k": 0, "season": "summer"},
    {"name": "Azalee Violet", "c": 4, "m": 54, "y": 3, "k": 0, "season": "summer"},
    {"name": "Sweet Lilac", "c": 15, "m": 25, "y": 5, "k": 0, "season": "summer"},
    {"name": "Victoria Blue", "c": 76, "m": 8, "y": 22, "k": 0, "season": "summer"},
    {"name": "Tropical Aqua", "c": 56, "m": 9, "y": 19, "k": 0, "season": "summer"},
    {"name": "Ice Lemonade", "c": 0, "m": 6, "y": 56, "k": 0, "season": "summer"},
    {"name": "Mystic Coral", "c": 0, "m": 50, "y": 36, "k": 0, "season": "summer"},
    {"name": "Opal Pink", "c": 0, "m": 30, "y": 3, "k": 0, "season": "summer"},
    {"name": "Pale Mint", "c": 20, "m": 3, "y": 5, "k": 0, "season": "summer"},
    {"name": "Blooming Purple", "c": 42, "m": 37, "y": 0, "k": 0, "season": "summer"},
    {"name": "Vivi Lavender", "c": 11, "m": 43, "y": 7, "k": 0, "season": "summer"},
    {"name": "Rosy Beige", "c": 11, "m": 36, "y": 39, "k": 0, "season": "summer"},
    {"name": "Pale Rose", "c": 5, "m": 25, "y": 29, "k": 0, "season": "summer"},
    {"name": "Lime Stone", "c": 0, "m": 22, "y": 31, "k": 0, "season": "summer"},
    {"name": "Pure Rose", "c": 0, "m": 16, "y": 18, "k": 0, "season": "summer"},
    {"name": "Smoothie Blue", "c": 19, "m": 7, "y": 0, "k": 0, "season": "summer"},
    {"name": "Lovely Pink", "c": 0, "m": 53, "y": 14, "k": 0, "season": "summer"},
    {"name": "Rosy Pure", "c": 2, "m": 26, "y": 21, "k": 0, "season": "summer"},
    {"name": "Cream Yellow", "c": 0, "m": 4, "y": 34, "k": 0, "season": "summer"},
    {"name": "Camel Bloom", "c": 0, "m": 27, "y": 22, "k": 0, "season": "summer"},
    {"name": "Fein Pink", "c": 11, "m": 63, "y": 33, "k": 0, "season": "summer"},
    {"name": "Brown Ocher", "c": 40, "m": 56, "y": 65, "k": 13, "season": "summer"},
    {"name": "Camel Brown", "c": 55, "m": 68, "y": 71, "k": 33, "season": "summer"},
    {"name": "Neutral Peach", "c": 4, "m": 24, "y": 29, "k": 0, "season": "summer"},
    {"name": "Light Sienna", "c": 8, "m": 35, "y": 39, "k": 0, "season": "summer"},
    {"name": "Tender Beige", "c": 0, "m": 18, "y": 23, "k": 0, "season": "summer"},
    {"name": "Raspberry Pink", "c": 10, "m": 81, "y": 35, "k": 0, "season": "summer"},
    {"name": "Camel Beige", "c": 7, "m": 25, "y": 34, "k": 0, "season": "summer"},
    {"name": "Camel Pink", "c": 10, "m": 39, "y": 35, "k": 0, "season": "summer"},
    {"name": "Charming Peach", "c": 2, "m": 26, "y": 19, "k": 0, "season": "summer"},
    {"name": "Ash Choco", "c": 50, "m": 60, "y": 52, "k": 21, "season": "summer"},
    {"name": "Ashmo Gray", "c": 57, "m": 57, "y": 56, "k": 18, "season": "summer"},
    {"name": "Pinky Rosy", "c": 0, "m": 15, "y": 18, "k": 0, "season": "summer"},
    {"name": "Plum Black", "c": 64, "m": 78, "y": 71, "k": 43, "season": "summer"},
    {"name": "Ocher Peach", "c": 11, "m": 33, "y": 39, "k": 0, "season": "summer"},
    {"name": "White Rosy", "c": 2, "m": 26, "y": 17, "k": 0, "season": "summer"},
    {"name": "Peach Sand", "c": 5, "m": 23, "y": 30, "k": 0, "season": "summer"}
]

autumn_list = [
    {"name": "Amber Glow", "c": 0, "m": 52, "y": 60, "k": 0, "season": "autumn"},
    {"name": "Autumn Sky", "c": 67, "m": 18, "y": 17, "k": 0, "season": "autumn"},
    {"name": "Nude Bronze", "c": 12, "m": 33, "y": 36, "k": 0, "season": "autumn"},
    {"name": "Windy Ivory", "c": 0, "m": 16, "y": 23, "k": 0, "season": "autumn"},
    {"name": "Pure Tan", "c": 0, "m": 26, "y": 26, "k": 0, "season": "autumn"},
    {"name": "Rose Velvet", "c": 7, "m": 57, "y": 37, "k": 0, "season": "autumn"},
    {"name": "Pecan Bronze", "c": 34, "m": 56, "y": 64, "k": 0, "season": "autumn"},
    {"name": "Pea Greenery", "c": 57, "m": 14, "y": 79, "k": 2, "season": "autumn"},
    {"name": "Tan Brown", "c": 33, "m": 46, "y": 59, "k": 5, "season": "autumn"},
    {"name": "Autumn Pink", "c": 7, "m": 79, "y": 42, "k": 0, "season": "autumn"},
    {"name": "Rich Purple", "c": 55, "m": 81, "y": 29, "k": 4, "season": "autumn"},
    {"name": "Classic Khaki", "c": 58, "m": 46, "y": 69, "k": 26, "season": "autumn"},
    {"name": "Green Forest", "c": 75, "m": 34, "y": 78, "k": 19, "season": "autumn"},
    {"name": "Camel Beige", "c": 27, "m": 46, "y": 59, "k": 3, "season": "autumn"},
    {"name": "Charming Red", "c": 18, "m": 85, "y": 89, "k": 10, "season": "autumn"},
    {"name": "Hazelnut Farm", "c": 16, "m": 38, "y": 44, "k": 1, "season": "autumn"},
    {"name": "Stable Coral", "c": 8, "m": 42, "y": 46, "k": 0, "season": "autumn"},
    {"name": "Zen Blue", "c": 80, "m": 42, "y": 46, "k": 7, "season": "autumn"},
    {"name": "Rust Caramel", "c": 15, "m": 65, "y": 91, "k": 0, "season": "autumn"},
    {"name": "Orange Caramel", "c": 6, "m": 47, "y": 77, "k": 0, "season": "autumn"},
    {"name": "Camel Mild", "c": 9, "m": 32, "y": 39, "k": 0, "season": "autumn"},
    {"name": "Khakimo Brown", "c": 50, "m": 60, "y": 80, "k": 25, "season": "autumn"},
    {"name": "Ruby Red", "c": 15, "m": 100, "y": 100, "k": 14, "season": "autumn"},
    {"name": "Moss Olive", "c": 47, "m": 32, "y": 85, "k": 8, "season": "autumn"},
    {"name": "Mustard Sand", "c": 5, "m": 33, "y": 100, "k": 0, "season": "autumn"},
    {"name": "Baby Beige", "c": 0, "m": 13, "y": 24, "k": 0, "season": "autumn"},
    {"name": "Red Bean", "c": 27, "m": 63, "y": 47, "k": 7, "season": "autumn"},
    {"name": "Honey Mustard", "c": 26, "m": 36, "y": 93, "k": 0, "season": "autumn"},
    {"name": "Woody Beige", "c": 9, "m": 32, "y": 42, "k": 0, "season": "autumn"},
    {"name": "Chai Latte", "c": 8, "m": 31, "y": 42, "k": 0, "season": "autumn"},
    {"name": "Nobel Brown", "c": 48, "m": 73, "y": 77, "k": 46, "season": "autumn"},
    {"name": "Cherry Burgandy", "c": 47, "m": 86, "y": 82, "k": 35, "season": "autumn"},
    {"name": "Cotton Beige", "c": 4, "m": 23, "y": 33, "k": 0, "season": "autumn"},
    {"name": "ShaSha Cameo", "c": 8, "m": 39, "y": 47, "k": 0, "season": "autumn"},
    {"name": "Mud Black", "c": 59, "m": 66, "y": 80, "k": 48, "season": "autumn"},
    {"name": "Soul Brown", "c": 52, "m": 73, "y": 72, "k": 42, "season": "autumn"},
    {"name": "Ebony Brown", "c": 51, "m": 66, "y": 69, "k": 38, "season": "autumn"},
    {"name": "Mahogany Brick", "c": 23, "m": 77, "y": 86, "k": 18, "season": "autumn"},
    {"name": "Hawaiian Ocean", "c": 71, "m": 15, "y": 27, "k": 0, "season": "autumn"},
    {"name": "Tender Baby", "c": 3, "m": 22, "y": 33, "k": 0, "season": "autumn"},
    {"name": "Vanilla Beige", "c": 0, "m": 17, "y": 20, "k": 0, "season": "autumn"},
    {"name": "Birch Brown", "c": 0, "m": 23, "y": 30, "k": 0, "season": "autumn"}
]

winter_list = [
    {"name": "Rosy Sable", "c": 12, "m": 41, "y": 35, "k": 0, "season": "winter"},
    {"name": "Cherry Rose", "c": 14, "m": 87, "y": 53, "k": 2, "season": "winter"},
    {"name": "Camel Beige", "c": 14, "m": 44, "y": 37, "k": 2, "season": "winter"},
    {"name": "Pearl Birch", "c": 0, "m": 18, "y": 22, "k": 0, "season": "winter"},
    {"name": "Maroon Cream", "c": 15, "m": 41, "y": 47, "k": 3, "season": "winter"},
    {"name": "Vague Lilac", "c": 10, "m": 18, "y": 13, "k": 0, "season": "winter"},
    {"name": "Scot Gray", "c": 40, "m": 35, "y": 36, "k": 1, "season": "winter"},
    {"name": "Blue Whale", "c": 87, "m": 70, "y": 25, "k": 9, "season": "winter"},
    {"name": "Wan Lemon", "c": 4, "m": 4, "y": 95, "k": 0, "season": "winter"},
    {"name": "Purple Velvet", "c": 60, "m": 78, "y": 29, "k": 8, "season": "winter"},
    {"name": "Blue Festival", "c": 80, "m": 69, "y": 12, "k": 0, "season": "winter"},
    {"name": "Allure Violet", "c": 67, "m": 85, "y": 21, "k": 1, "season": "winter"},
    {"name": "Rhapsody Red", "c": 15, "m": 100, "y": 100, "k": 20, "season": "winter"},
    {"name": "Sable Pink", "c": 8, "m": 54, "y": 47, "k": 0, "season": "winter"},
    {"name": "Pine Forest", "c": 100, "m": 40, "y": 48, "k": 12, "season": "winter"},
    {"name": "Rosy Shell", "c": 0, "m": 22, "y": 23, "k": 0, "season": "winter"},
    {"name": "Moody Indigo", "c": 85, "m": 77, "y": 38, "k": 22, "season": "winter"},
    {"name": "Ash Black", "c": 70, "m": 58, "y": 44, "k": 35, "season": "winter"},
    {"name": "Bisque Beige", "c": 0, "m": 25, "y": 25, "k": 0, "season": "winter"},
    {"name": "Shark Black", "c": 67, "m": 60, "y": 54, "k": 65, "season": "winter"},
    {"name": "Indio Red", "c": 44, "m": 90, "y": 51, "k": 18, "season": "winter"},
    {"name": "Tropical Pink", "c": 13, "m": 82, "y": 32, "k": 0, "season": "winter"},
    {"name": "Bronze Beige", "c": 9, "m": 33, "y": 39, "k": 0, "season": "winter"},
    {"name": "Ginger Peach", "c": 8, "m": 39, "y": 45, "k": 0, "season": "winter"},
    {"name": "Clay Beige", "c": 13, "m": 38, "y": 48, "k": 0, "season": "winter"},
    {"name": "Cream Hazelnut", "c": 30, "m": 45, "y": 47, "k": 5, "season": "winter"},
    {"name": "Rosy Brown", "c": 13, "m": 35, "y": 41, "k": 2, "season": "winter"},
    {"name": "Pigeon Purple", "c": 50, "m": 55, "y": 38, "k": 8, "season": "winter"},
    {"name": "Peacock Green", "c": 93, "m": 13, "y": 46, "k": 0, "season": "winter"},
    {"name": "Plum Magenta", "c": 36, "m": 93, "y": 38, "k": 9, "season": "winter"},
    {"name": "Kiss Wine", "c": 35, "m": 100, "y": 92, "k": 30, "season": "winter"},
    {"name": "Sand Beige", "c": 0, "m": 16, "y": 22, "k": 0, "season": "winter"},
    {"name": "Tawny Beige", "c": 8, "m": 28, "y": 33, "k": 0, "season": "winter"},
    {"name": "Juicy Berry", "c": 48, "m": 85, "y": 38, "k": 10, "season": "winter"},
    {"name": "Verde Green", "c": 100, "m": 41, "y": 62, "k": 10, "season": "winter"},
    {"name": "Currant Brown", "c": 53, "m": 70, "y": 72, "k": 45, "season": "winter"},
    {"name": "Violet Brown", "c": 60, "m": 75, "y": 80, "k": 52, "season": "winter"},
    {"name": "Morron Grayish", "c": 65, "m": 68, "y": 82, "k": 45, "season": "winter"},
    {"name": "Indigo Black", "c": 64, "m": 65, "y": 56, "k": 55, "season": "winter"},
    {"name": "Coco Black", "c": 59, "m": 80, "y": 65, "k": 45, "season": "winter"},
    {"name": "Rosy Cashew", "c": 2, "m": 25, "y": 25, "k": 0, "season": "winter"},
    {"name": "Cloud Beige", "c": 1, "m": 25, "y": 22, "k": 0, "season": "winter"}
]

# RGB로 변환
for color in spring_list:
    color["rgb"] = cmyk_to_rgb(color["c"], color["m"], color["y"], color["k"])
for color in summer_list:
    color["rgb"] = cmyk_to_rgb(color["c"], color["m"], color["y"], color["k"])
for color in autumn_list:
    color["rgb"] = cmyk_to_rgb(color["c"], color["m"], color["y"], color["k"])
for color in winter_list:
    color["rgb"] = cmyk_to_rgb(color["c"], color["m"], color["y"], color["k"])
