const size = Number.parseInt(process.argv[2], 10);
const tokens = process.argv.slice(3);
if (!Number.isSafeInteger(size) || size < 0 || size > 5000000 || tokens.length !== 8) process.exit(2);
const values = tokens.map((token) => {
  if (!/^-?[0-9]+$/.test(token)) process.exit(2);
  return Number.parseInt(token, 10);
});
let checksum = 0;
for (let i = 0; i < size; i++) checksum += values[i % values.length];
process.stdout.write(`checksum=${checksum} processed=${size}\n`);
