/**
 * VidStudio v2 - Remotion engine config.
 * Note: When using the Node.JS APIs, this file does not apply.
 */
import { Config } from "@remotion/cli/config";

Config.setVideoImageFormat("jpeg");
Config.setOverwriteOutput(true);
Config.setChromiumOpenGlRenderer("angle");
Config.setDefaultPremountInSeconds(1);
