import { app } from "./app.js";
import { config } from "./config.js";

app.listen(config.port, () => {
  console.log(`✅ API d'administration sur http://localhost:${config.port}`);
});
