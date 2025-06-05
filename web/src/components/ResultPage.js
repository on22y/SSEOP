import React, { forwardRef } from 'react';
import springPaletteImage from '../image/personal_palette/spring_palette.png';
import summerPaletteImage from '../image/personal_palette/summer_palette.png';
import autumnPaletteImage from '../image/personal_palette/autumn_palette.png';
import winterPaletteImage from '../image/personal_palette/winter_palette.png';

const colorToImageMap = {
  spring: springPaletteImage,
  summer: summerPaletteImage,
  autumn: autumnPaletteImage,
  winter: winterPaletteImage,
};

const personalColorToKoreanMap = {
  spring: '봄 웜톤',
  summer: '여름 쿨톤',
  autumn: '가을 웜톤',
  winter: '겨울 쿨톤',
};

const ResultPage = forwardRef(
  ({ nickname, personalColor, seasonKeyForPalette, onSaveImage, onStyleCheck, onGoBack }, ref) => {
    const currentRecommendedColorsImage = personalColor ? colorToImageMap[personalColor.toLowerCase()] : null;
    const koreanPersonalColor = personalColor
      ? personalColorToKoreanMap[personalColor.toLowerCase()] || personalColor
      : '알 수 없음';

    return (
      <div className="page-container result-page">
        <div className="result-content" ref={ref}>
          <h2>{nickname}님의 퍼스널 컬러 진단 결과</h2>
          <div className="result-section">
            <h3>나의 퍼스널 컬러:</h3>
            <p className="personal-color-text">{koreanPersonalColor}</p>
          </div>
          <div className="result-section">
            <h3>어울리는 색상:</h3>
            {currentRecommendedColorsImage ? (
              <img
                src={currentRecommendedColorsImage}
                alt={`${koreanPersonalColor} 어울리는 색상 팔레트`}
                className="recommended-colors-image"
              />
            ) : (
              <p>추천 색상 이미지를 불러올 수 없습니다. (컬러: {personalColor || '알 수 없음'})</p>
            )}
          </div>
        </div>
        <div className="result-actions">
          <button onClick={onSaveImage} className="action-button">
            결과 이미지로 저장
          </button>
          <button onClick={onStyleCheck} className="action-button">
            현재 스타일 점검
          </button>
          <button onClick={onGoBack} className="action-button secondary">
            처음으로
          </button>
        </div>
      </div>
    );
  }
);

export default ResultPage;
