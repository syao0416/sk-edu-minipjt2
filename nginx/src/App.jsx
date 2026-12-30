import { Link, Navigate, Route, Routes } from "react-router-dom";
import StatusPage from "./StatusPage.jsx";

export default function App() {
  return (
    <>
      <nav>
        <Link to="/target">보호 대상 앱</Link> | <Link to="/admin">보안관리</Link>
      </nav>
      <Routes>
        <Route path="/" element={<Navigate to="/target" replace />} />
        <Route path="/target" element={<StatusPage key="target" title="보호 대상 앱" url="/api/target/status" />} />
        <Route path="/admin" element={<StatusPage key="admin" title="보안관리" url="/api/admin/status" />} />
      </Routes>
    </>
  );
}
