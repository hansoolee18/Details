const log = require('electron-log');
const { app } = require('electron');

const electronLogger = (() => {
    // if (process.env.NODE_ENV === 'development') {
    //     return console;
    // }
    log.transports.file.setAppName('DeTAILS');
    log.transports.file.resolvePathFn = () => {
        try {
            const p = `${app.getPath('userData')}/logs/main.log`;
            return p;
        } catch (e) {
            return require('path').join(require('os').homedir(), '.details-logs', 'main.log');
        }
    };
    try { console.log('Log path: ', `${app.getPath('userData')}/logs/main.log`); } catch (e) {}
    console = Object.assign(console, log.functions);
    console.log;
    return console;
})();

module.exports = {
    electronLogger
};
