using System;
using System.Collections.Generic;
using System.IO;
using System.Text;

class LzxDecoder
{
    const int MIN_MATCH = 2;
    const int NUM_CHARS = 256;
    const int PRETREE_NUM_ELEMENTS = 20;
    const int ALIGNED_NUM_ELEMENTS = 8;
    const int NUM_PRIMARY_LENGTHS = 7;
    const int NUM_SECONDARY_LENGTHS = 249;

    static readonly uint[] PositionBase;
    static readonly byte[] ExtraBits;

    static LzxDecoder()
    {
        ExtraBits = new byte[51];
        for (int i = 0, j = 0; i <= 50; i += 2)
        {
            ExtraBits[i] = ExtraBits[i + 1 < 51 ? i + 1 : 50] = (byte)j;
            if (i != 0 && j < 17) j++;
        }
        PositionBase = new uint[51];
        uint basePos = 0;
        for (int i = 0; i <= 50; i++)
        {
            PositionBase[i] = basePos;
            basePos += (uint)(1 << ExtraBits[i]);
        }
    }

    readonly int windowSize;
    readonly int numPositionSlots;
    readonly int mainTreeElements;
    readonly byte[] window;
    int windowPos;
    uint r0 = 1, r1 = 1, r2 = 1;
    bool headerRead = false;
    int intelFilesize = 0;
    int blockType = 0;
    int blockRemaining = 0;
    int blockLen = 0;

    byte[] pretreeLen = new byte[PRETREE_NUM_ELEMENTS];
    byte[] mainTreeLen;
    byte[] lengthTreeLen = new byte[NUM_SECONDARY_LENGTHS];
    byte[] alignedLen = new byte[ALIGNED_NUM_ELEMENTS];

    ushort[] pretreeTable;
    ushort[] mainTreeTable;
    ushort[] lengthTreeTable;
    ushort[] alignedTable;

    const int PRETREE_TABLEBITS = 6;
    const int MAINTREE_TABLEBITS = 12;
    const int LENGTH_TABLEBITS = 12;
    const int ALIGNED_TABLEBITS = 7;

    byte[] src;
    int srcPos;
    int srcEnd;
    uint bitBuf;
    int bitsLeft;

    public LzxDecoder(int windowBits)
    {
        windowSize = 1 << windowBits;
        window = new byte[windowSize];
        if (windowBits == 21) numPositionSlots = 50;
        else if (windowBits == 20) numPositionSlots = 42;
        else numPositionSlots = windowBits << 1;
        mainTreeElements = NUM_CHARS + (numPositionSlots << 3);
        mainTreeLen = new byte[mainTreeElements];
    }

    void InitBitStream(byte[] data, int offset, int length)
    {
        src = data;
        srcPos = offset;
        srcEnd = offset + length;
        bitBuf = 0;
        bitsLeft = 0;
    }

    void EnsureBits(int n)
    {
        while (bitsLeft < n)
        {
            uint word = 0;
            if (srcPos + 1 < srcEnd)
            {
                word = (uint)(src[srcPos] | (src[srcPos + 1] << 8));
                srcPos += 2;
            }
            else if (srcPos < srcEnd)
            {
                word = src[srcPos++];
            }
            bitBuf |= word << (16 - bitsLeft);
            bitsLeft += 16;
        }
    }

    uint PeekBits(int n)
    {
        if (n == 0) return 0;
        if (n > 16)
        {
            uint hi = ReadBits(16);
            uint lo = ReadBits(n - 16);
            return (hi << (n - 16)) | lo;
        }
        EnsureBits(n);
        return bitBuf >> (32 - n);
    }

    void RemoveBits(int n)
    {
        bitBuf <<= n;
        bitsLeft -= n;
    }

    uint ReadBits(int n)
    {
        if (n == 0) return 0;
        if (n > 16)
        {
            uint hi = ReadBits(16);
            uint lo = ReadBits(n - 16);
            return (hi << (n - 16)) | lo;
        }
        EnsureBits(n);
        uint val = bitBuf >> (32 - n);
        bitBuf <<= n;
        bitsLeft -= n;
        return val;
    }

    static ushort[] BuildTable(int nsyms, int nbits, byte[] lengths)
    {
        uint tableMask = 1u << nbits;
        ushort[] table = new ushort[tableMask + (nsyms << 2)];
        uint pos = 0;
        uint bitMask = tableMask >> 1;
        uint nextSymbol = tableMask;

        for (int bitNum = 1; bitNum <= nbits; bitNum++)
        {
            for (int sym = 0; sym < nsyms; sym++)
            {
                if (lengths[sym] == bitNum)
                {
                    uint leaf = pos;
                    pos += bitMask;
                    if (pos > tableMask) throw new InvalidDataException("Huffman table overrun");
                    while (leaf < pos) table[leaf++] = (ushort)sym;
                }
            }
            bitMask >>= 1;
        }

        if (pos != tableMask)
        {
            for (uint sym = pos; sym < tableMask; sym++) table[sym] = 0xFFFF;
            pos <<= 16;
            tableMask <<= 16;
            bitMask = 1u << 15;
            for (int bitNum = nbits + 1; bitNum <= 16; bitNum++)
            {
                for (int sym = 0; sym < nsyms; sym++)
                {
                    if (lengths[sym] == bitNum)
                    {
                        uint leaf = pos >> 16;
                        for (int fill = 0; fill < bitNum - nbits; fill++)
                        {
                            if (table[leaf] == 0xFFFF)
                            {
                                table[nextSymbol] = 0xFFFF;
                                table[nextSymbol + 1] = 0xFFFF;
                                table[leaf] = (ushort)nextSymbol;
                                nextSymbol += 2;
                            }
                            leaf = table[leaf];
                            if (((pos >> (15 - fill)) & 1) != 0) leaf++;
                        }
                        table[leaf] = (ushort)sym;
                        pos += bitMask;
                        if (pos > tableMask) throw new InvalidDataException("Huffman overflow");
                    }
                }
                bitMask >>= 1;
            }
        }
        return table;
    }

    int ReadHuffSym(ushort[] table, byte[] lengths, int nbits, int maxSyms)
    {
        EnsureBits(16);
        int sym = table[bitBuf >> (32 - nbits)];
        if (sym >= maxSyms)
        {
            uint bit = 1u << (31 - nbits);
            do
            {
                sym = table[sym + (((bitBuf & bit) != 0) ? 1 : 0)];
                bit >>= 1;
            } while (sym >= maxSyms);
        }
        int len = lengths[sym];
        bitBuf <<= len;
        bitsLeft -= len;
        return sym;
    }

    void ReadLengths(byte[] lens, int first, int last)
    {
        for (int i = 0; i < PRETREE_NUM_ELEMENTS; i++)
            pretreeLen[i] = (byte)ReadBits(4);
        pretreeTable = BuildTable(PRETREE_NUM_ELEMENTS, PRETREE_TABLEBITS, pretreeLen);

        int x = first;
        while (x < last)
        {
            int z = ReadHuffSym(pretreeTable, pretreeLen, PRETREE_TABLEBITS, PRETREE_NUM_ELEMENTS);
            if (z == 17)
            {
                int y = (int)ReadBits(4) + 4;
                while (y-- > 0) lens[x++] = 0;
            }
            else if (z == 18)
            {
                int y = (int)ReadBits(5) + 20;
                while (y-- > 0) lens[x++] = 0;
            }
            else if (z == 19)
            {
                int y = (int)ReadBits(1) + 4;
                z = ReadHuffSym(pretreeTable, pretreeLen, PRETREE_TABLEBITS, PRETREE_NUM_ELEMENTS);
                int val = lens[x] - z;
                if (val < 0) val += 17;
                while (y-- > 0) lens[x++] = (byte)val;
            }
            else
            {
                int val = lens[x] - z;
                if (val < 0) val += 17;
                lens[x++] = (byte)val;
            }
        }
    }

    public void DecompressFrame(byte[] inData, int inOff, int inLen, byte[] outData, int outOff, int outLen)
    {
        InitBitStream(inData, inOff, inLen);
        if (!headerRead)
        {
            uint intel = ReadBits(1);
            if (intel != 0)
            {
                uint hi = ReadBits(16);
                uint lo = ReadBits(16);
                intelFilesize = (int)((hi << 16) | lo);
            }
            headerRead = true;
        }

        int togo = outLen;
        int outPtr = outOff;

        while (togo > 0)
        {
            if (blockRemaining == 0)
            {
                blockType = (int)ReadBits(3);
                uint hi = ReadBits(16);
                uint lo = ReadBits(8);
                blockRemaining = (int)((hi << 8) | lo);
                blockLen = blockRemaining;

                if (blockType == 2) // ALIGNED
                {
                    for (int i = 0; i < ALIGNED_NUM_ELEMENTS; i++)
                        alignedLen[i] = (byte)ReadBits(3);
                    alignedTable = BuildTable(ALIGNED_NUM_ELEMENTS, ALIGNED_TABLEBITS, alignedLen);
                }

                if (blockType == 1 || blockType == 2)
                {
                    ReadLengths(mainTreeLen, 0, NUM_CHARS);
                    ReadLengths(mainTreeLen, NUM_CHARS, mainTreeElements);
                    mainTreeTable = BuildTable(mainTreeElements, MAINTREE_TABLEBITS, mainTreeLen);
                    ReadLengths(lengthTreeLen, 0, NUM_SECONDARY_LENGTHS);
                    lengthTreeTable = BuildTable(NUM_SECONDARY_LENGTHS, LENGTH_TABLEBITS, lengthTreeLen);
                }
                else if (blockType == 3) // UNCOMPRESSED
                {
                    // Align bitstream to 16-bit boundary, rewind unused bytes
                    EnsureBits(16);
                    if (bitsLeft > 16) srcPos -= 2;
                    bitsLeft = 0;
                    bitBuf = 0;
                    r0 = BitConverter.ToUInt32(src, srcPos); srcPos += 4;
                    r1 = BitConverter.ToUInt32(src, srcPos); srcPos += 4;
                    r2 = BitConverter.ToUInt32(src, srcPos); srcPos += 4;
                }
                else
                {
                    throw new InvalidDataException("Invalid LZX block type: " + blockType);
                }
            }

            int thisRun = Math.Min(blockRemaining, togo);
            blockRemaining -= thisRun;
            togo -= thisRun;

            if (blockType == 1 || blockType == 2)
            {
                while (thisRun > 0)
                {
                    int mainElem = ReadHuffSym(mainTreeTable, mainTreeLen, MAINTREE_TABLEBITS, mainTreeElements);
                    if (mainElem < NUM_CHARS)
                    {
                        byte b = (byte)mainElem;
                        window[windowPos] = b;
                        windowPos = (windowPos + 1) & (windowSize - 1);
                        outData[outPtr++] = b;
                        thisRun--;
                    }
                    else
                    {
                        mainElem -= NUM_CHARS;
                        int matchLen = mainElem & NUM_PRIMARY_LENGTHS;
                        if (matchLen == NUM_PRIMARY_LENGTHS)
                            matchLen += ReadHuffSym(lengthTreeTable, lengthTreeLen, LENGTH_TABLEBITS, NUM_SECONDARY_LENGTHS);
                        matchLen += MIN_MATCH;

                        int matchOffset = mainElem >> 3;
                        if (matchOffset > 2)
                        {
                            uint extra = ExtraBits[matchOffset];
                            uint verbatimBits = 0;
                            uint alignedBits = 0;
                            if (blockType == 2 && extra >= 3)
                            {
                                verbatimBits = ReadBits((int)extra - 3) << 3;
                                alignedBits = (uint)ReadHuffSym(alignedTable, alignedLen, ALIGNED_TABLEBITS, ALIGNED_NUM_ELEMENTS);
                                matchOffset = (int)(PositionBase[matchOffset] - 2 + verbatimBits + alignedBits);
                            }
                            else
                            {
                                verbatimBits = ReadBits((int)extra);
                                matchOffset = (int)(PositionBase[matchOffset] - 2 + verbatimBits);
                            }
                            r2 = r1;
                            r1 = r0;
                            r0 = (uint)matchOffset;
                        }
                        else if (matchOffset == 0)
                        {
                            matchOffset = (int)r0;
                        }
                        else if (matchOffset == 1)
                        {
                            matchOffset = (int)r1;
                            r1 = r0;
                            r0 = (uint)matchOffset;
                        }
                        else
                        {
                            matchOffset = (int)r2;
                            r2 = r0;
                            r0 = (uint)matchOffset;
                        }

                        int runSrc = (windowPos - matchOffset) & (windowSize - 1);
                        thisRun -= matchLen;
                        for (int i = 0; i < matchLen; i++)
                        {
                            byte b = window[runSrc];
                            runSrc = (runSrc + 1) & (windowSize - 1);
                            window[windowPos] = b;
                            windowPos = (windowPos + 1) & (windowSize - 1);
                            outData[outPtr++] = b;
                        }
                    }
                }
            }
            else if (blockType == 3)
            {
                for (int i = 0; i < thisRun; i++)
                {
                    byte b = src[srcPos++];
                    window[windowPos] = b;
                    windowPos = (windowPos + 1) & (windowSize - 1);
                    outData[outPtr++] = b;
                }
            }
        }
    }
}

class Program
{
    static uint ReadBE32(byte[] b, int p)
    {
        return ((uint)b[p] << 24) | ((uint)b[p + 1] << 16) | ((uint)b[p + 2] << 8) | b[p + 3];
    }

    static ushort ReadBE16(byte[] b, int p)
    {
        return (ushort)((b[p] << 8) | b[p + 1]);
    }

    static void WriteBE32(byte[] b, int p, uint v)
    {
        b[p] = (byte)(v >> 24);
        b[p + 1] = (byte)(v >> 16);
        b[p + 2] = (byte)(v >> 8);
        b[p + 3] = (byte)v;
    }

    static byte[] DecompressChunk(byte[] data, int off)
    {
        uint tag = ReadBE32(data, off);
        if (tag != 0x9E2A83C1) throw new InvalidDataException("Bad UE3 chunk tag: 0x" + tag.ToString("X8"));
        uint blockSize = ReadBE32(data, off + 4);
        uint compTotal = ReadBE32(data, off + 8);
        uint uncompTotal = ReadBE32(data, off + 12);

        int p = off + 16;
        var blocks = new List<Tuple<int, int>>();
        uint acc = 0;
        while (acc < uncompTotal)
        {
            int bc = (int)ReadBE32(data, p);
            int bu = (int)ReadBE32(data, p + 4);
            p += 8;
            blocks.Add(Tuple.Create(bc, bu));
            acc += (uint)bu;
        }

        byte[] output = new byte[uncompTotal];
        int outPos = 0;
        for (int bi = 0; bi < blocks.Count; bi++)
        {
            var blk = blocks[bi];
            int bc = blk.Item1;
            int bu = blk.Item2;
            var dec = new LzxDecoder(17);
            int q = p;
            int blkEnd = p + bc;
            int blockOut = 0;
            int fi = 0;
            while (blockOut < bu && q < blkEnd)
            {
                int fu, fc;
                if (data[q] == 0xFF)
                {
                    fu = ReadBE16(data, q + 1);
                    fc = ReadBE16(data, q + 3);
                    q += 5;
                }
                else
                {
                    fu = 0x8000;
                    fc = ReadBE16(data, q);
                    q += 2;
                }
                if (fc == 0) break;
                int actualOut = Math.Min(fu, bu - blockOut);
                try
                {
                    dec.DecompressFrame(data, q, fc, output, outPos + blockOut, actualOut);
                }
                catch (Exception ex)
                {
                    Console.Error.WriteLine(string.Format("  blk={0} fi={1} q=0x{2:X} fu={3} fc={4} actualOut={5}: {6}", bi, fi, q, fu, fc, actualOut, ex.Message));
                    throw;
                }
                q += fc;
                blockOut += actualOut;
                fi++;
            }
            if (blockOut != bu)
                throw new InvalidDataException(string.Format("Block output mismatch: got {0}, expected {1}", blockOut, bu));
            outPos += bu;
            p += bc;
        }
        return output;
    }

    static void DecompressPackage(string inPath, string outPath)
    {
        byte[] data = File.ReadAllBytes(inPath);
        uint magic = ReadBE32(data, 0);
        if (magic != 0x9E2A83C1) throw new InvalidDataException("Not BE UE3 file");
        uint second = ReadBE32(data, 4);

        // Whole-file compressed (e.g. GearGame.xxx, Startup.xxx, ScriptPatch_GearGame.bin)
        if (second == 0x00020000)
        {
            byte[] raw = DecompressChunk(data, 0);
            File.WriteAllBytes(outPath, raw);
            Console.WriteLine(string.Format("Decompressed whole-file {0}: {1:N0} -> {2:N0} bytes", Path.GetFileName(inPath), data.Length, raw.Length));
            return;
        }

        // Chunk-compressed UE3 package (e.g. GEARGAMESIEGE_SF.xxx)
        uint totalHdr = ReadBE32(data, 8);
        int flen = (int)ReadBE32(data, 12);
        int p = 16 + flen;
        int pkgFlagsPos = p;
        uint pkgFlags = ReadBE32(data, p); p += 4;
        uint nameCnt = ReadBE32(data, p);
        uint nameOff = ReadBE32(data, p + 4);
        uint expCnt = ReadBE32(data, p + 8);
        uint expOff = ReadBE32(data, p + 12);
        uint impCnt = ReadBE32(data, p + 16);
        uint impOff = ReadBE32(data, p + 20);
        p += 24;
        p += 4; // DependsOffset
        p += 4; // ImportExportGuidsOffset
        p += 4; // ImportGuidsCount
        p += 4; // ExportGuidsCount
        p += 4; // ThumbnailTableOffset
        p += 16; // Guid
        uint genCnt = ReadBE32(data, p); p += 4;
        p += (int)genCnt * 12; // Generations (3 uints each)
        p += 8; // EngineVersion + CookerVersion
        int compFlagsPos = p;
        uint compFlags = ReadBE32(data, p); p += 4;
        int chunkCntPos = p;
        uint chunkCnt = ReadBE32(data, p); p += 4;

        if (compFlags == 0 || chunkCnt == 0)
        {
            File.WriteAllBytes(outPath, data);
            Console.WriteLine(string.Format("{0} is already uncompressed.", Path.GetFileName(inPath)));
            return;
        }

        var chunks = new List<Tuple<uint, uint, uint, uint>>();
        uint maxEnd = 0;
        for (int i = 0; i < chunkCnt; i++)
        {
            uint uOff = ReadBE32(data, p);
            uint uSz = ReadBE32(data, p + 4);
            uint cOff = ReadBE32(data, p + 8);
            uint cSz = ReadBE32(data, p + 12);
            p += 16;
            chunks.Add(Tuple.Create(uOff, uSz, cOff, cSz));
            if (uOff + uSz > maxEnd) maxEnd = uOff + uSz;
        }

        // Preserve uncompressed prefix before first chunk's uncompressed offset (summary header)
        byte[] outBuf = new byte[maxEnd];
        // Copy header up to chunkCntPos + 4, plus trailing summary fields after chunk table (PackageSource, AdditionalPackagesToCook, TextureAllocations)
        int afterChunks = p;
        int firstUncomp = (int)chunks[0].Item1;
        // Wait: summary ends at firstUncomp (NameOffset). Keep exact offsets by zeroing CompressedChunks and keeping header padded to firstUncomp!
        // Actually in UE3, SerializePackageFileSummary reads CompressedChunks (0 elements = 4 bytes) then PackageSource (4 bytes), AdditionalPackagesToCook (array), TextureAllocations (if any).
        // Let's copy the tail after chunk table right after chunkCnt=0!
        int tailLen = (int)chunks[0].Item3 - afterChunks; // wait: tail is between end of chunks array and first chunk's CompressedOffset
        Array.Copy(data, 0, outBuf, 0, chunkCntPos);
        WriteBE32(outBuf, pkgFlagsPos, pkgFlags & ~0x02000000u); // clear PKG_StoreCompressed
        WriteBE32(outBuf, compFlagsPos, 0);
        WriteBE32(outBuf, chunkCntPos, 0);
        if (tailLen > 0)
        {
            Array.Copy(data, afterChunks, outBuf, chunkCntPos + 4, Math.Min(tailLen, firstUncomp - (chunkCntPos + 4)));
        }

        for (int i = 0; i < chunks.Count; i++)
        {
            var c = chunks[i];
            try
            {
                byte[] dec = DecompressChunk(data, (int)c.Item3);
                if (dec.Length != c.Item2)
                    throw new InvalidDataException(string.Format("Chunk {0} size mismatch: {1} != {2}", i, dec.Length, c.Item2));
                Array.Copy(dec, 0, outBuf, (int)c.Item1, dec.Length);
            }
            catch (Exception ex)
            {
                Console.Error.WriteLine(string.Format("Failed on chunk {0}/{1} at 0x{2:X} (uOff=0x{3:X} uSz=0x{4:X} cSz=0x{5:X}): {6}", i, chunks.Count, c.Item3, c.Item1, c.Item2, c.Item4, ex.Message));
                throw;
            }
        }

        File.WriteAllBytes(outPath, outBuf);
        Console.WriteLine(string.Format("Decompressed package {0} ({1} chunks): {2:N0} -> {3:N0} bytes", Path.GetFileName(inPath), chunkCnt, data.Length, outBuf.Length));
    }

    static int Main(string[] args)
    {
        if (args.Length < 2)
        {
            Console.WriteLine("Usage: ue3_lzx <input> <output>");
            return 1;
        }
        DecompressPackage(args[0], args[1]);
        return 0;
    }
}
