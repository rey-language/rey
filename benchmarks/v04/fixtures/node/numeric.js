const size = Number.parseInt(process.argv[2], 10);
if (!Number.isSafeInteger(size) || size < 0 || size > 10000000) process.exit(2);
let state = 1;
let checksum = 0;
for (let i = 0; i < size; i++) {
  state = (state * 48271) % 2147483647;
  checksum += state % 1024;
}
process.stdout.write(`checksum=${checksum} processed=${size}\n`);
