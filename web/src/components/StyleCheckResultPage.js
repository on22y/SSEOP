import React from 'react';

function StyleCheckResultPage({
  personalColor,
  clothesMatch,
  messageGood,
  messageBad,
  exampleImageGood,
  exampleImageBad,
  onGoBack,
}) {
  const isGoodMatch = clothesMatch; // API 응답에서 true/false로 온다고 가정
  console.log('StyleCheckResultPage received clothesMatch:', clothesMatch);

  return (
    <div className="page-container style-check-result-page">
      <h2>스타일 점검 결과</h2>
      <div className={`match-status ${isGoodMatch ? 'good' : 'bad'}`}>{isGoodMatch ? 'GOOD :)' : 'BAD :('}</div>
      <p className="match-message">{isGoodMatch ? messageGood : messageBad}</p>
      <p>나의 퍼스널 컬러: {personalColor}</p>

      {isGoodMatch && exampleImageGood && (
        <img src={exampleImageGood} alt="Good Match Example" className="example-image" />
      )}
      {!isGoodMatch && exampleImageBad && (
        <img src={exampleImageBad} alt="Bad Match Example / Recommendation" className="example-image" />
      )}

      <button onClick={onGoBack} className="action-button secondary">
        결과 페이지로 돌아가기
      </button>
    </div>
  );
}

export default StyleCheckResultPage;
