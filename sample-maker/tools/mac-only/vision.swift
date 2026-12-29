// Cuts the person out of each frame, so a big word or a folder can pass behind the head. Mac only: it uses Apple's own Vision, nothing to download.
// sample.py builds it once by itself (needs Apple's Command Line Tools).   vision masks <inDir> <outDir>   one mask PNG (white = person) for each .jpg
import CoreImage
import Foundation
import ImageIO
import Vision

let args = CommandLine.arguments
guard args.count == 4, args[1] == "masks" else { print("vision masks <inDir> <outDir>"); exit(2) }
let ctx = CIContext(), req = VNGeneratePersonSegmentationRequest()
req.qualityLevel = .accurate
req.outputPixelFormat = kCVPixelFormatType_OneComponent8
for f in try FileManager.default.contentsOfDirectory(atPath: args[2]).filter({ $0.hasSuffix(".jpg") }).sorted() {
    guard let src = CGImageSourceCreateWithURL(URL(fileURLWithPath: args[2] + "/" + f) as CFURL, nil), let img = CGImageSourceCreateImageAtIndex(src, 0, nil) else { continue }
    try VNImageRequestHandler(cgImage: img).perform([req])
    guard let buf = req.results?.first?.pixelBuffer else { continue }
    let m = CIImage(cvPixelBuffer: buf)
    try ctx.writePNGRepresentation(of: m.transformed(by: CGAffineTransform(scaleX: CGFloat(img.width) / m.extent.width, y: CGFloat(img.height) / m.extent.height)),
                                   to: URL(fileURLWithPath: args[3] + "/" + f.replacingOccurrences(of: ".jpg", with: ".png")), format: .L8, colorSpace: CGColorSpaceCreateDeviceGray())
}
