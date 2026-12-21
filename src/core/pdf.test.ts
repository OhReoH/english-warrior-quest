import { describe, expect, it } from 'vitest';
import { buildImagePdf, jpegDataUrlToBytes, pdfBlob } from './pdf';

const text = (bytes: Uint8Array) => String.fromCharCode(...bytes);

describe('零依赖图片转 PDF', () => {
  it('构造的 PDF 有合法头、xref 与 EOF', () => {
    const jpeg = new Uint8Array([0xff, 0xd8, 0xff, 0xe0, 0x00, 0x10, 0xff, 0xd9]);
    const pdf = buildImagePdf(jpeg, 750, 1200);
    const s = text(pdf);
    expect(s.startsWith('%PDF-1.4')).toBe(true);
    expect(s).toContain('/Type /Catalog');
    expect(s).toContain('/Type /Pages /Kids [3 0 R] /Count 1');
    expect(s).toContain('/Subtype /Image');
    expect(s).toContain('/Filter /DCTDecode');
    expect(s).toContain('/MediaBox [0 0 563 900]');
    expect(s).toContain('xref\n0 6\n');
    expect(s).toContain('trailer\n<< /Size 6 /Root 1 0 R >>');
    expect(s.trimEnd().endsWith('%%EOF')).toBe(true);
  });

  it('xref 里的对象偏移指向正确的 "N 0 obj"', () => {
    const jpeg = new Uint8Array([0xff, 0xd8, 0xff, 0xd9]);
    const bytes = buildImagePdf(jpeg, 100, 200);
    const s = text(bytes);
    const xrefAt = s.indexOf('xref\n0 6\n');
    const entries = s.slice(xrefAt).split('\n').slice(3, 8);
    for (let i = 0; i < 5; i++) {
      const offset = Number(entries[i].slice(0, 10));
      expect(s.slice(offset, offset + 7)).toBe(`${i + 1} 0 obj`);
    }
  });

  it('JPEG 字节完整嵌入图像流', () => {
    const jpeg = new Uint8Array([0xff, 0xd8, 0x01, 0x02, 0x03, 0xff, 0xd9]);
    const s = text(buildImagePdf(jpeg, 10, 10));
    expect(s).toContain('/Length 7 >>\nstream\n');
    expect(s).toContain(String.fromCharCode(...jpeg));
  });

  it('非法参数抛错', () => {
    expect(() => buildImagePdf(new Uint8Array(), 10, 10)).toThrow();
    expect(() => buildImagePdf(new Uint8Array([1]), 0, 10)).toThrow();
  });

  it('dataURL 解码出原始字节', () => {
    const bytes = jpegDataUrlToBytes('data:image/jpeg;base64,//4=');
    expect(Array.from(bytes)).toEqual([0xff, 0xfe]);
    expect(() => jpegDataUrlToBytes('data:image/png;base64,AAAA')).toThrow();
  });

  it('产出 Blob 类型为 application/pdf', () => {
    const blob = pdfBlob(new Uint8Array([1, 2, 3]));
    expect(blob.type).toBe('application/pdf');
    expect(blob.size).toBe(3);
  });
});
