import { useEffect, useState } from "react";

// 연결 확인용 임시 화면. 실제 보호 대상 앱/관제 화면으로 교체한다.
export default function StatusPage({ title, url }) {
  const [message, setMessage] = useState("연결 확인 중...");

  useEffect(() => {
    fetch(url)
      .then((response) => {
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return response.json();
      })
      .then((data) => setMessage(`연결 성공: ${data.service} / ${data.database}`))
      .catch((error) => setMessage(`연결 실패: ${error.message}`));
  }, [url]);

  return (
    <main>
      <h1>{title}</h1>
      <p>{message}</p>
    </main>
  );
}
