import axios from "axios";

const api = axios.create({
  baseURL: "http://127.0.0.1:8001",
  headers: {
    Authorization: "Token ${process.env.REACT_APP_API_TOKEN}",
  },
});

export default api;
