/**
 * 零依赖 PNG/Canvas → PDF：把一张 JPEG 图像嵌入单页 PDF。
 *
 * PDF 原生支持 DCTDecode（即 JPEG），所以只要拿到 JPEG 字节流，
 * 就能构造一个只含一页、满版图片的合法 PDF。中文由 Canvas 预先绘制成图，
 * 因此无需在 PDF 里嵌入中文字体，也不会有乱码。
 *
 * 核心 buildImagePdf 只处理字节，不依赖 DOM，便于单测；
 * jpegDataUrlToPdf 负责从 dataURL 解出字节并调用核心。
 */

/** 把字符串按 Latin-1 写入字节数组（PDF 词条全是 ASCII）。 */
function ascii(str: string): number[] {
  const out: number[] = [];
  for (let i = 0; i < str.length; i++) out.push(str.charCodeAt(i) & 0xff);
  return out;
}

/**
 * 构造单页 PDF：页面尺寸 = 图像像素按 72dpi 换算（1px = 0.75pt）。
 * @param jpeg JPEG 字节
 * @param width 图像像素宽
 * @param height 图像像素高
 */
export function buildImagePdf(jpeg: Uint8Array, width: number, height: number): Uint8Array {
  if (!jpeg.length || width <= 0 || height <= 0) throw new Error('图像参数无效');
  const pageW = Math.round(width * 0.75);
  const pageH = Math.round(height * 0.75);
  // 对象：1=Catalog 2=Pages 3=Page 4=Image 5=Content
  const dicts: string[] = [];
  dicts.push('<< /Type /Catalog /Pages 2 0 R >>');
  dicts.push('<< /Type /Pages /Kids [3 0 R] /Count 1 >>');
  dicts.push(`<< /Type /Page /Parent 2 0 R /MediaBox [0 0 ${pageW} ${pageH}] ` +
    `/Resources << /XObject << /Im0 4 0 R >> >> /Contents 5 0 R >>`);
  const content = `q\n${pageW} 0 0 ${pageH} 0 0 cm\n/Im0 Do\nQ\n`;
  dicts.push(`<< /Length ${ascii(content).length} >>\nstream\n${content}endstream`);

  const chunks: number[] = [];
  const push = (arr: number[]) => { for (const b of arr) chunks.push(b); };
  push(ascii('%PDF-1.4\n'));
  const offsets: number[] = [0]; // offsets[n] = 对象 n 的字节偏移

  const writeObj = (n: number, body: string) => {
    offsets[n] = chunks.length;
    push(ascii(`${n} 0 obj\n${body}\nendobj\n`));
  };
  writeObj(1, dicts[0]);
  writeObj(2, dicts[1]);
  writeObj(3, dicts[2]);
  // 对象 4：图像 XObject，stream 里是原始 JPEG 字节
  offsets[4] = chunks.length;
  push(ascii('4 0 obj\n'));
  push(ascii(`<< /Type /XObject /Subtype /Image /Width ${width} /Height ${height} ` +
    `/ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length ${jpeg.length} >>\nstream\n`));
  push(Array.from(jpeg));
  push(ascii('\nendstream\nendobj\n'));
  writeObj(5, dicts[3]);

  const xrefStart = chunks.length;
  push(ascii('xref\n0 6\n'));
  push(ascii('0000000000 65535 f \n'));
  for (let i = 1; i <= 5; i++) {
    push(ascii(`${`${offsets[i]}`.padStart(10, '0')} 00000 n \n`));
  }
  push(ascii(`trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n${xrefStart}\n%%EOF\n`));
  return new Uint8Array(chunks);
}

/** 从 `data:image/jpeg;base64,xxx` 解出字节。 */
export function jpegDataUrlToBytes(dataUrl: string): Uint8Array {
  const match = dataUrl.match(/^data:image\/jpeg;base64,(.+)$/);
  if (!match) throw new Error('不是 JPEG dataURL');
  const bin = atob(match[1]);
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  return bytes;
}

/** 把 PDF 字节包成 Blob 供下载。 */
export function pdfBlob(bytes: Uint8Array): Blob {
  return new Blob([bytes as BlobPart], { type: 'application/pdf' });
}
