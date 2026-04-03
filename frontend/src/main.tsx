import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import App from "./App.tsx";
import TierList from "./pages/TierList.tsx";
import UnitItems from "./pages/UnitItems.tsx";
import CompBuilder from "./pages/CompBuilder.tsx";
import "./style.css";

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <BrowserRouter>
      <Routes>
        <Route element={<App />}>
          <Route index element={<TierList />} />
          <Route path="items" element={<UnitItems />} />
          <Route path="builder" element={<CompBuilder />} />
        </Route>
      </Routes>
    </BrowserRouter>
  </React.StrictMode>
);
