// In-memory simplification. Preserve the source position/normal of each surviving vertex.
import { MeshoptSimplifier as simplifier } from './vendor/meshoptimizer/meshopt_simplifier.js';
import { createInterface } from 'node:readline';

await simplifier.ready;
const decode = (Type, str) => {
    const buf = Buffer.from(str, 'base64');
    return new Type(buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength));
};
for await (const line of createInterface({input: process.stdin})) {
    const {positions, indices, attributes, weights, target, tolerance} = JSON.parse(line);
    const [out, error] = simplifier.simplifyWithAttributes(
        decode(Uint32Array, indices), decode(Float32Array, positions), 3,
        decode(Float32Array, attributes), weights.length, weights, null, target * 3, tolerance,
        ['LockBorder', 'PreserveFolds', 'ErrorAbsolute']);
    const compact = Buffer.from(out.buffer, out.byteOffset, out.byteLength);
    process.stdout.write(JSON.stringify({indices: compact.toString('base64'), error}) + '\n');
}
