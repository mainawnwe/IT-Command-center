import react from "@vitejs/plugin-react";
const t = { target: "http://127.0.0.1:8000", changeOrigin: false };
export default { plugins: [react()], server: { proxy: { "/api": t, "/api-auth": t, "/static": t, "/admin": t } } };
