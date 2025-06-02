import React, { useState, useRef } from 'react';

function InputPage({ onSubmit }) {
  const [nickname, setNickname] = useState('');
  const [image1, setImage1] = useState(null);
  const [image2, setImage2] = useState(null);
  const [preview1, setPreview1] = useState(null);
  const [preview2, setPreview2] = useState(null);

  const fileInput1Ref = useRef(null);
  const fileInput2Ref = useRef(null);

  const handleImageChange = (e, setImage, setPreview) => {
    const file = e.target.files[0];
    if (file) {
      setImage(file);
      const reader = new FileReader();
      reader.onloadend = () => {
        setPreview(reader.result);
      };
      reader.readAsDataURL(file);
    } else {
      setImage(null);
      setPreview(null);
    }
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    onSubmit(nickname, image1, image2);
  };

  return (
    <div className="page-container input-page">
      <h2>기본 정보 입력</h2>
      <form onSubmit={handleSubmit}>
        <div className="form-group">
          <label htmlFor="nickname">닉네임:</label>
          <input type="text" id="nickname" value={nickname} onChange={(e) => setNickname(e.target.value)} required />
        </div>
        <div className="form-group image-upload-group">
          <div>
            <label>얼굴과 상반신이 나온 사진을 첨부해주세요.</label>
            <input
              type="file"
              accept="image/*"
              onChange={(e) => handleImageChange(e, setImage1, setPreview1)}
              ref={fileInput1Ref}
              required
            />
            <div className="inputpage_preview">
              {preview1 && <img src={preview1} alt="Preview 1" className="image-preview" />}
            </div>
          </div>
          <div>
            <label>A4용지를 들고 찍은 사진을 첨부해주세요.</label>
            <input
              type="file"
              accept="image/*"
              onChange={(e) => handleImageChange(e, setImage2, setPreview2)}
              ref={fileInput2Ref}
              required
            />
            <div className="inputpage_preview">
              {preview2 && <img src={preview2} alt="Preview 2" className="image-preview" />}
            </div>
          </div>
        </div>
        <button type="submit" className="submit-button">
          퍼스널 컬러 분석하기
        </button>
      </form>
    </div>
  );
}

export default InputPage;
