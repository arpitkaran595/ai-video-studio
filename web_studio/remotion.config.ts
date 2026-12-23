import { Config } from '@remotion/cli/config';

// Configure Remotion to use the verified host Google Chrome installation
Config.setBrowserExecutable('C:/Program Files/Google/Chrome/Application/chrome.exe');

// Set public directory for static asset resolution
Config.setPublicDir('public');

// Direct3D 11 GPU hardware acceleration
Config.setChromiumOpenGlRenderer('angle');

// Set primary codec to H.264
Config.setCodec('h264');

// Allow deterministic overwrites in headless rendering
Config.setOverwriteOutput(true);
