const size = Number.parseInt(process.argv[2], 10);
if (!Number.isSafeInteger(size) || size < 0 || size > 4096) process.exit(2);
let checksum = 0;
for (let round = 0; round < size; round++) {
  const values = Array.from({ length: 32 }, (_, index) => (round * 17 + index * 13) % 1009);
  for (const value of values) checksum += value;
}
process.stdout.write(`checksum=${checksum} processed=${size * 32}\n`);
