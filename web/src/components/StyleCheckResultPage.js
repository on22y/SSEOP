import React from 'react';

function StyleCheckResultPage({
  personalColor,
  clothesMatch,
  messageGood,
  messageBad,
  recommendedClothesImages, // App.js로부터 import된 이미지 배열을 받음
  onGoBack,
}) {
  const isGoodMatch = clothesMatch;
  console.log('StyleCheckResultPage received clothesMatch:', clothesMatch);
  console.log('StyleCheckResultPage received recommendedClothesImages:', recommendedClothesImages);

  // 이미지를 2개와 나머지로 분리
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
      {/* <p>나의 퍼스널 컬러: {personalColor}</p> */} {/* 필요에 따라 주석 해제 */}
      {/* 추천 옷 이미지 출력 */}
      {recommendedClothesImages && recommendedClothesImages.length > 0 && (
        <div className="recommended-clothes-container">
          {/* 상단 이미지 2개 */}
          {topImages.length > 0 && (
            <div className="image-gallery image-gallery-top">
              {topImages.map((imgSrc, index) => (
                <img
                  key={`top-${index}`}
                  src={imgSrc} // import된 이미지 변수를 직접 사용
                  alt={`${personalColor} 추천 옷 (상단) ${index + 1}`}
                  className="recommended-cloth-image"
                />
              ))}
            </div>
          )}
          {/* 하단 이미지 (최대 3개 또는 나머지) */}
          {bottomImages.length > 0 && (
            <div className="image-gallery image-gallery-bottom">
              {bottomImages.map((imgSrc, index) => (
                <img
                  key={`bottom-${index}`}
                  src={imgSrc} // import된 이미지 변수를 직접 사용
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
