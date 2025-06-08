import React from 'react';

function StyleCheckResultPage({
  personalColor,
  clothesMatch,
  messageGood,
  messageBad,
  recommendedClothesImages,
  onGoBack,
}) {
  const isGoodMatch = clothesMatch;
  console.log('StyleCheckResultPage received clothesMatch:', clothesMatch);
  console.log('StyleCheckResultPage received recommendedClothesImages:', recommendedClothesImages);

  const topImages = recommendedClothesImages ? recommendedClothesImages.slice(0, 2) : [];
  const bottomImages = recommendedClothesImages ? recommendedClothesImages.slice(2) : [];

  return (
    <div className="page-container style-check-result-page">
      <h2>스타일 점검 결과</h2>
      <div className={`match-status ${isGoodMatch ? 'good' : 'bad'}`}>
        {isGoodMatch ? 'GOOD MATCHING!' : 'BAD MATCHING!'}
      </div>
      <p className="match-message" style={{ whiteSpace: 'pre-line' }}>
        {isGoodMatch ? messageGood : messageBad}
      </p>
      {recommendedClothesImages && recommendedClothesImages.length > 0 && (
        <div className="recommended-clothes-container">
          {topImages.length > 0 && (
            <div className="image-gallery image-gallery-top">
              {topImages.map((imgSrc, index) => (
                <img
                  key={`top-${index}`}
                  src={imgSrc}
                  alt={`${personalColor} 추천 옷 (상단) ${index + 1}`}
                  className="recommended-cloth-image"
                />
              ))}
            </div>
          )}
          {bottomImages.length > 0 && (
            <div className="image-gallery image-gallery-bottom">
              {bottomImages.map((imgSrc, index) => (
                <img
                  key={`bottom-${index}`}
                  src={imgSrc}
                  alt={`${personalColor} 추천 옷 (하단) ${index + 1}`}
                  className="recommended-cloth-image"
                />
              ))}
            </div>
          )}
        </div>
      )}
      <button onClick={onGoBack} className="action-button secondary">
        결과 페이지로 돌아가기
      </button>
    </div>
  );
}

export default StyleCheckResultPage;
