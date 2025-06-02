import React, { useState, useRef } from 'react';
import InputPage from './components/InputPage';
import ResultPage from './components/ResultPage';
import StyleCheckResultPage from './components/StyleCheckResultPage';
import html2canvas from 'html2canvas';
import './App.css';

// Spring Images - 실제 이미지 파일 경로와 확장자를 정확히 확인하세요.
import spring1 from './image/spring_clothes/spring1.jpg';
import spring2 from './image/spring_clothes/spring2.jpg';
import spring3 from './image/spring_clothes/spring3.jpg';
import spring4 from './image/spring_clothes/spring4.jpg';
import spring5 from './image/spring_clothes/spring5.jpg';

// Summer Images
import summer1 from './image/summer_clothes/summer1.jpg';
import summer2 from './image/summer_clothes/summer2.jpg';
import summer3 from './image/summer_clothes/summer3.jpg';
import summer4 from './image/summer_clothes/summer4.jpg';
import summer5 from './image/summer_clothes/summer5.jpg';

// Autumn Images
import autumn1 from './image/autumn_clothes/autumn1.jpg';
import autumn2 from './image/autumn_clothes/autumn2.jpg';
import autumn3 from './image/autumn_clothes/autumn3.jpg';
import autumn4 from './image/autumn_clothes/autumn4.jpg';
import autumn5 from './image/autumn_clothes/autumn5.jpg';

// Winter Images
import winter1 from './image/winter_clothes/winter1.jpg';
import winter2 from './image/winter_clothes/winter2.jpg';
import winter3 from './image/winter_clothes/winter3.jpg';
import winter4 from './image/winter_clothes/winter4.jpg';
import winter5 from './image/winter_clothes/winter5.jpg';

// import된 이미지들을 계절별로 묶음
const clothesImagesBySeason = {
  Spring: [spring1, spring2, spring3, spring4, spring5],
  Summer: [summer1, summer2, summer3, summer4, summer5],
  Autumn: [autumn1, autumn2, autumn3, autumn4, autumn5],
  Winter: [winter1, winter2, winter3, winter4, winter5],
};

// API 응답 값 (예: "Spring")을 위 객체들의 키로 사용하기 위한 매핑
const apiValueToSeasonKey = {
  Spring: 'Spring',
  Summer: 'Summer',
  Autumn: 'Autumn',
  Winter: 'Winter',
  // API가 "spring_warm" 등으로 응답하면 여기에 매핑 추가:
  // "spring_warm": "Spring",
};

const API_ENDPOINT = 'https://10c7-210-178-1-5.ngrok-free.app/api/get_personal_and_clothes_tone'; // 실제 사용하시는 URL로 업데이트

const personalColorKoreanMap = {
  Spring: '봄 웜톤',
  Summer: '여름 쿨톤',
  Autumn: '가을 웜톤',
  Winter: '겨울 쿨톤',
};

function App() {
  const [currentPage, setCurrentPage] = useState('input');
  const [nickname, setNickname] = useState('');
  const [apiResponse, setApiResponse] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState('');

  const resultPageRef = useRef(null);

  const handleAnalysisSubmit = async (nick, img1File, img2File) => {
    if (!nick || !img1File || !img2File) {
      setError('닉네임과 사진 2장을 모두 업로드해주세요.');
      return;
    }
    setIsLoading(true);
    setError('');
    setNickname(nick);

    const formData = new FormData();
    formData.append('nickname', nick);
    formData.append('selfie_file', img1File);
    formData.append('paper_file', img2File);

    try {
      console.log('Sending request to:', API_ENDPOINT);
      const response = await fetch(API_ENDPOINT, {
        method: 'POST',
        body: formData,
        headers: {
          'ngrok-skip-browser-warning': 'true',
        },
      });

      console.log('Response status:', response.status);

      if (!response.ok) {
        const errorText = await response.text().catch(() => '서버 응답 오류 (텍스트 파싱 실패)');
        console.error('API Error Response Text:', errorText);
        throw new Error(`HTTP error! status: ${response.status}, message: ${errorText}`);
      }

      const responseText = await response.text();
      console.log('API Response Text (raw):', `"${responseText}"`);

      const parts = responseText.split(',');
      if (parts.length !== 2 || !parts[0] || !parts[1]) {
        console.error('API 응답 분리 실패:', parts);
        throw new Error('API 응답 형식이 올바르지 않습니다. (예: 봄웜,가을웜)');
      }

      const personalColorApiValue = parts[0].trim();
      const clothesColorTone = parts[1].trim();

      const pColorLower = personalColorApiValue.toLowerCase();
      const cColorLower = clothesColorTone.toLowerCase();
      const isMatch = pColorLower === cColorLower;

      console.log(
        `Comparing: "${pColorLower}" (from "${personalColorApiValue}") with "${cColorLower}" (from "${clothesColorTone}") -> Result: ${isMatch}`
      );
      console.log('Value for clothes_personal_color_match will be:', isMatch);

      const seasonKey = apiValueToSeasonKey[personalColorApiValue] || personalColorApiValue;
      const personalColorKorean = personalColorKoreanMap[seasonKey] || seasonKey;

      const recommendedImportedImages = clothesImagesBySeason[seasonKey] || [];
      console.log('Recommended clothes images (from import):', recommendedImportedImages);

      const mockApiResponse = {
        personal_color: personalColorKorean,
        personal_color_api_value: personalColorApiValue,
        clothes_personal_color_match: isMatch,
        recommended_clothes_images: recommendedImportedImages, // ResultPage와 StyleCheckResultPage 모두 이 배열 사용
        example_image_good_match_url: '', // 필요하다면 다른 용도로 사용하거나 제거
        example_image_bad_match_url: '', // 필요하다면 다른 용도로 사용하거나 제거
        recommended_clothes_images: recommendedImportedImages,
        message_good_match: `당신의 퍼스널컬러대로 잘 입으셨네요!\n${personalColorKorean}에 맞는 옷 몇 가지를 추천해드릴게요.`,
        message_bad_match: `당신의 퍼스널컬러와 매칭이 안됩니다!\n${personalColorKorean}에 맞는 옷 몇 가지를 추천해드릴게요.`,
      };

      console.log('mockApiResponse to be set:', mockApiResponse);
      setApiResponse(mockApiResponse);
      setCurrentPage('result');
    } catch (err) {
      console.error('API Error (Fetch or Parsing):', err);
      setError(`분석 중 오류가 발생했습니다: ${err.message}`);
    } finally {
      setIsLoading(false);
    }
  };

  const handleSaveImage = () => {
    if (resultPageRef.current) {
      html2canvas(resultPageRef.current, { useCORS: true, allowTaint: true })
        .then((canvas) => {
          const image = canvas.toDataURL('image/png');
          const link = document.createElement('a');
          link.href = image;
          link.download = `${nickname}_퍼스널컬러_결과.png`;
          document.body.appendChild(link);
          link.click();
          document.body.removeChild(link);
        })
        .catch((err) => {
          console.error('이미지 저장 오류:', err);
          setError('이미지 저장 중 오류가 발생했습니다. 콘솔을 확인해주세요.');
        });
    }
  };

  const handleStyleCheck = () => {
    if (apiResponse) {
      setCurrentPage('styleCheckResult');
    } else {
      setError('스타일 점검을 위한 분석 결과가 없습니다. 먼저 퍼스널 컬러 분석을 진행해주세요.');
    }
  };

  const handleGoBackToInput = () => {
    setCurrentPage('input');
    setNickname('');
    setApiResponse(null);
    setError('');
  };

  const handleGoBackToResult = () => {
    setCurrentPage('result');
  };

  return (
    <div className="App">
      <header className="App-header">
        <h1>퍼스널 컬러 진단</h1>
      </header>
      <main>
        {isLoading && (
          <div className="loading">
            <div className="loading-spinner"></div>
            분석 중입니다...
          </div>
        )}
        {error && (
          <div className="error-message">
            {error} <button onClick={() => setError('')}>닫기</button>
          </div>
        )}

        {currentPage === 'input' && <InputPage onSubmit={handleAnalysisSubmit} />}

        {currentPage === 'result' && apiResponse && (
          <ResultPage
            ref={resultPageRef}
            nickname={nickname}
            personalColor={apiResponse.personal_color}
            recommendedColorsImage={apiResponse.recommended_colors_image_url}
            onSaveImage={handleSaveImage}
            onStyleCheck={handleStyleCheck}
            onGoBack={handleGoBackToInput}
          />
        )}

        {currentPage === 'styleCheckResult' &&
          apiResponse &&
          (console.log('Rendering StyleCheckResultPage with clothesMatch:', apiResponse.clothes_personal_color_match),
          (
            <StyleCheckResultPage
              personalColor={apiResponse.personal_color}
              clothesMatch={apiResponse.clothes_personal_color_match}
              messageGood={apiResponse.message_good_match}
              messageBad={apiResponse.message_bad_match}
              recommendedClothesImages={apiResponse.recommended_clothes_images}
              onGoBack={handleGoBackToResult}
            />
          ))}
      </main>
    </div>
  );
}

export default App;
