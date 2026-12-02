import { loadFont as loadCinzel } from "@remotion/google-fonts/Cinzel";
import { loadFont as loadInter } from "@remotion/google-fonts/Inter";
import { loadFont as loadOswald } from "@remotion/google-fonts/Oswald";

const cinzel = loadCinzel("normal", { weights: ["600", "700", "800"], subsets: ["latin"] });
const oswald = loadOswald("normal", { weights: ["500", "600", "700"], subsets: ["latin"] });
const inter = loadInter("normal", { weights: ["400", "500", "600", "700"], subsets: ["latin"] });

export const FONTS = {
  serif: cinzel.fontFamily,
  display: oswald.fontFamily,
  sans: inter.fontFamily,
};
