import React, { forwardRef } from 'react'; // forwardRef import

// forwardRef를 사용하여 ref를 내부 DOM 요소로 전달
const ResultPage = forwardRef(
  ({ nickname, personalColor, recommendedColorsImage, onSaveImage, onStyleCheck, onGoBack }, ref) => {
    return (
      // 이 div가 이미지로 캡처될 부분입니다.
      <div className="page-container result-page" ref={ref}>
        <div className="result-content">
          {' '}
          {/* 실제 내용만 캡처하기 위한 내부 div */}
          <h2>{nickname}님의 퍼스널 컬러 진단 결과</h2>
          <div className="result-section">
            <h3>나의 퍼스널 컬러:</h3>
            <p className="personal-color-text">{personalColor}</p>
          </div>
          <div className="result-section">
            <h3>어울리는 색상:</h3>
            {recommendedColorsImage ? (
              <img src={recommendedColorsImage} alt="어울리는 색상 팔레트" className="recommended-colors-image" />
            ) : (
              <p>추천 색상 이미지를 불러올 수 없습니다.</p>
            )}
          </div>
        </div>
        {/* 버튼들은 캡처 영역 밖에 위치 */}
        <div className="result-actions">
          <button onClick={onSaveImage} className="action-button">
            결과 이미지로 저장
          </button>
          <button onClick={onStyleCheck} className="action-button">
            스타일 점검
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
