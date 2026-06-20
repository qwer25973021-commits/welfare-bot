const http = require('https');

const url = 'https://www.mohw.go.kr/rss/board.es?mid=a10503000000&bid=0027&info';
const CORS_PROXIES = [
    `https://api.codetabs.com/v1/proxy?quest=${url}`, // without encodeURIComponent
    `https://thingproxy.freeboard.io/fetch/${encodeURIComponent(url)}`,
    `https://api.allorigins.win/raw?url=${encodeURIComponent(url)}`
];

async function testProxy(proxyUrl) {
    console.log(`Testing: ${proxyUrl}`);
    return new Promise((resolve, reject) => {
        const req = http.get(proxyUrl, (res) => {
            let data = '';
            res.on('data', chunk => data += chunk);
            res.on('end', () => {
                console.log(`Status: ${res.statusCode}`);
                console.log(`Response start: ${data.substring(0, 150)}`);
                resolve();
            });
        }).on('error', err => {
            console.error('Error:', err.message);
            resolve();
        });
        
        // Timeout
        req.setTimeout(8000, () => {
            console.error('Timeout!');
            req.destroy();
            resolve();
        });
    });
}

async function run() {
    for (const proxy of CORS_PROXIES) {
        await testProxy(proxy);
        console.log('---');
    }
}
run();
