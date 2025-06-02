import React, { useState, useRef } from 'react';
import InputPage from './components/InputPage';
import ResultPage from './components/ResultPage';
import StyleCheckResultPage from './components/StyleCheckResultPage';
import html2canvas from 'html2canvas';
import './App.css';

// 중요: 이 API_ENDPOINT는 ngrok 실행 시마다 변경될 수 있습니다.
// ngrok 실행 후 터미널에 나오는 Forwarding 주소로 업데이트해주세요.
const API_ENDPOINT = 'https://a78c-210-178-1-5.ngrok-free.app/api/get_personal_and_clothes_tone';
// 예시: const API_ENDPOINT = "https://f32b-xxxx-xxxx.ngrok-free.app/api/get_personal_and_clothes_tone";

function App() {
  const [currentPage, setCurrentPage] = useState('input'); // 'input', 'result', 'styleCheckResult'
  const [nickname, setNickname] = useState('');
  // const [image1, setImage1] = useState(null); // 파일 객체 자체는 이제 직접 관리 안 함
  // const [image2, setImage2] = useState(null);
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
    formData.append('nickname', nick); // FastAPI에서는 현재 이 값을 사용하지 않지만, 필요하다면 추가
    formData.append('selfie_file', img1File); // FastAPI의 'selfie_file'과 일치
    formData.append('paper_file', img2File); // FastAPI의 'paper_file'과 일치

    try {
      console.log('Sending request to:', API_ENDPOINT);
      const response = await fetch(API_ENDPOINT, {
        method: 'POST',
        body: formData,
        headers: {
          'ngrok-skip-browser-warning': 'true', // ngrok 경고 페이지 스킵
        },
      });

      console.log('Response status:', response.status);

      if (!response.ok) {
        const errorText = await response.text().catch(() => '서버 응답 오류 (텍스트 파싱 실패)');
        console.error('API Error Response Text:', errorText);
        throw new Error(`HTTP error! status: ${response.status}, message: ${errorText}`);
      }

      // FastAPI에서 PlainTextResponse로 "봄웜,가을웜" 형태의 문자열을 반환한다고 가정
      const responseText = await response.text();
      console.log('API Response Text:', responseText);
      const [personalColor, clothesColorTone] = responseText.split(',');

      if (!personalColor || !clothesColorTone) {
        throw new Error('API 응답 형식이 올바르지 않습니다. (예: 봄웜,가을웜)');
      }

      // API 응답 구조에 맞춰서 아래 객체를 구성해야 합니다.
      // 현재는 최소한의 정보로 구성, 실제 API 응답에 맞춰 확장 필요
      const mockApiResponse = {
        personal_color: personalColor.trim(), // 예: "봄웜"
        // clothes_color_name: "API에서 받아와야 함", // 옷 색상 이름 (현재 API는 톤만 반환)
        clothes_personal_color_match: personalColor.trim() === clothesColorTone.trim(), // 직접 비교
        recommended_colors_image_url: `https://via.placeholder.com/300x150/text=${personalColor.trim()}+Colors`, // 임시 이미지
        example_image_good_match_url: 'https://via.placeholder.com/200x200/text=Good+Match+Example', // 임시
        example_image_bad_match_url: 'https://via.placeholder.com/200x200/text=Bad+Match+Example', // 임시
        message_good_match: '당신의 퍼스널컬러대로 잘 입으셨네요!',
        message_bad_match: '당신의 퍼스널컬러와 매칭이 안됩니다! 어울리는 색상과 옷을 추천해드릴게요.',
      };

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
          // allowTaint 추가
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
        {isLoading && <div className="loading">분석 중입니다...</div>}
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

        {currentPage === 'styleCheckResult' && apiResponse && (
          <StyleCheckResultPage
            personalColor={apiResponse.personal_color}
            clothesMatch={apiResponse.clothes_personal_color_match}
            messageGood={apiResponse.message_good_match}
            messageBad={apiResponse.message_bad_match}
            exampleImageGood={apiResponse.example_image_good_match_url}
            example_image_bad_match_url={apiResponse.example_image_bad_match_url} // 속성 이름 수정
            onGoBack={handleGoBackToResult}
          />
        )}
      </main>
    </div>
  );
}

export default App;
