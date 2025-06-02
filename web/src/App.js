import React, { useState, useRef } from 'react';
import InputPage from './components/InputPage';
import ResultPage from './components/ResultPage';
import StyleCheckResultPage from './components/StyleCheckResultPage';
import html2canvas from 'html2canvas';
import './App.css';

// 중요: 이 API_ENDPOINT는 ngrok 실행 시마다 변경될 수 있습니다.
// ngrok 실행 후 터미널에 나오는 Forwarding 주소로 업데이트해주세요.
const API_ENDPOINT = 'https://10c7-210-178-1-5.ngrok-free.app/api/get_personal_and_clothes_tone'; // 실제 사용하시는 URL로 변경
// 예시: const API_ENDPOINT = "https://YOUR_NGROK_SUBDOMAIN.ngrok-free.app/api/get_personal_and_clothes_tone";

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
      console.log('API Response Text (raw):', `"${responseText}"`); // 원본 텍스트 확인

      const parts = responseText.split(',');
      // parts.length가 2인지, 각 요소가 존재하는지 더 안전하게 확인
      if (parts.length !== 2 || !parts[0] || !parts[1]) {
        console.error('API 응답 분리 실패:', parts);
        throw new Error('API 응답 형식이 올바르지 않습니다. (예: 봄웜,가을웜)');
      }

      const personalColor = parts[0].trim();
      const clothesColorTone = parts[1].trim();

      // isMatch 변수를 여기서 선언하고 계산합니다.
      const pColorLower = personalColor.toLowerCase();
      const cColorLower = clothesColorTone.toLowerCase();
      const isMatch = pColorLower === cColorLower;

      // 디버깅 로그: isMatch 계산 후
      console.log(
        `Comparing: "${pColorLower}" (from "${personalColor}") with "${cColorLower}" (from "${clothesColorTone}") -> Result: ${isMatch}`
      );
      console.log('Value for clothes_personal_color_match will be:', isMatch);

      const mockApiResponse = {
        personal_color: personalColor, // trim된 값 사용
        clothes_personal_color_match: isMatch, // 여기서 계산된 isMatch 사용 (toLowerCase 비교 결과)
        recommended_colors_image_url: `https://via.placeholder.com/300x150/text=${personalColor}+Colors`,
        example_image_good_match_url: 'https://via.placeholder.com/200x200/text=Good+Match+Example',
        example_image_bad_match_url: 'https://via.placeholder.com/200x200/text=Bad+Match+Example',
        message_good_match: '당신의 퍼스널컬러대로 잘 입으셨네요!',
        message_bad_match: '당신의 퍼스널컬러와 매칭이 안됩니다! 어울리는 색상과 옷을 추천해드릴게요.',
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
          // 디버깅 로그 추가
          (console.log('Rendering StyleCheckResultPage with clothesMatch:', apiResponse.clothes_personal_color_match),
          (
            <StyleCheckResultPage
              personalColor={apiResponse.personal_color}
              clothesMatch={apiResponse.clothes_personal_color_match}
              messageGood={apiResponse.message_good_match}
              messageBad={apiResponse.message_bad_match}
              exampleImageGood={apiResponse.example_image_good_match_url}
              example_image_bad_match_url={apiResponse.example_image_bad_match_url}
              onGoBack={handleGoBackToResult}
            />
          ))}
      </main>
    </div>
  );
}

export default App;
