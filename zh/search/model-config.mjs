// Keep build-time document embeddings and browser queries on the same encoder.
export const MODEL = Object.freeze({
    id: 'Xenova/multilingual-e5-small',
    revision: '761b726dd34fb83930e26aab4e9ac3899aa1fa78',
    dtype: 'q8',
    pooling: 'mean',
    normalize: true,
    dimensions: 384,
    maxLength: 512,
});
export const TRANSFORMERS_VERSION = '3.8.1';
export const RERANKER = Object.freeze({
    id: 'RenatoMAP77/mmarco-mMiniLMv2-L12-H384-v1-onnx',
    revision: '4e6067dee3b4b4621db70601cf7210c5cf82ca0a',
    dtype: 'q8',
    maxLength: 512,
});
