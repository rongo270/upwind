// outside-check.js - THE OUTSIDE ROBOT's script. AWS (CloudWatch Synthetics) runs it every 15 minutes from
// OUTSIDE our network, over the internet, like a real visitor. Two checks:
//   1. the web page opens: answer 200, and it is OUR page (it says "Mail Detector")
//   2. the health check answers "ok"
// If either fails, this run fails → after 2 failed runs in a row, the alarm outside-check-failed rings.
// WEBSITE (the load balancer's address) comes from monitoring-outside-check.tf. It never sends an email.
//
// Called by: AWS Synthetics (monitoring-outside-check.tf zips it as nodejs/node_modules/outside-check.js)
// Uses:      AWS's own Synthetics library (built into the runtime) - nothing of ours

const synthetics = require('Synthetics');
const log = require('SyntheticsLogger');

const site = new URL(process.env.WEBSITE);

function getRequest(path) {
  return {
    protocol: site.protocol, // "http:" - our site has no https yet
    hostname: site.hostname,
    port: site.port || 80,
    path,
    method: 'GET',
    headers: { 'User-Agent': 'mail-detector-outside-check' },
  };
}

function readBody(response) {
  return new Promise((resolve, reject) => {
    let body = '';
    response.on('data', (chunk) => { body += chunk; });
    response.on('end', () => resolve(body));
    response.on('error', reject);
  });
}

function expectOkWith(what, wantedText) {
  return async (response) => {
    if (response.statusCode !== 200) {
      throw new Error(`${what}: the answer was ${response.statusCode}, not 200`);
    }
    const body = await readBody(response);
    if (!body.includes(wantedText)) {
      throw new Error(`${what}: the answer doesn't say ${wantedText}`);
    }
    log.info(`${what}: OK`);
  };
}

exports.handler = async () => {
  await synthetics.executeHttpStep('The page opens', getRequest('/'), expectOkWith('The page', 'Mail Detector'));
  await synthetics.executeHttpStep('The health check', getRequest('/api/health'), expectOkWith('The health check', '"ok"'));
};
