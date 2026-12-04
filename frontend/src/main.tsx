import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

const root = document.getElementById("root");
if (!root) throw new Error("Missing #root application mount.");
const application = import.meta.env.MODE === "classic"
  ? import("./classic/ClassicApp").then((module) => module.ClassicApp)
  : import("./innovative/InnovativeApp").then((module) => module.InnovativeApp);
void application.then((Application) => {
  createRoot(root).render(<StrictMode><Application /></StrictMode>);
});
