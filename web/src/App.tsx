import { Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import ProjectPage from "./pages/ProjectPage";
import CommandsPage from "./pages/CommandsPage";
import ExamplesPage from "./pages/ExamplesPage";
import SdkPage from "./pages/SdkPage";
import FeaturesPage from "./pages/FeaturesPage";
import ModelsPage from "./pages/ModelsPage";
import ImagesPage from "./pages/ImagesPage";
import DocumentsPage from "./pages/DocumentsPage";
import DitherPage from "./pages/DitherPage";
import LayoutPage from "./pages/LayoutPage";
import PythonPage from "./pages/PythonPage";
import FaqPage from "./pages/FaqPage";

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<ProjectPage />} />
        <Route path="commands" element={<CommandsPage />} />
        <Route path="examples" element={<ExamplesPage />} />
        <Route path="sdk" element={<SdkPage />} />
        <Route path="features" element={<FeaturesPage />} />
        <Route path="features/models" element={<ModelsPage />} />
        <Route path="features/images" element={<ImagesPage />} />
        <Route path="features/documents" element={<DocumentsPage />} />
        <Route path="features/dithering" element={<DitherPage />} />
        <Route path="features/layout" element={<LayoutPage />} />
        <Route path="python" element={<PythonPage />} />
        <Route path="faq" element={<FaqPage />} />
      </Route>
    </Routes>
  );
}
