// Lift the person out of a photo with macOS Vision (the same subject lift as Photos and
// Preview) and save them as a transparent PNG. macOS 14 or later.
//   swift cutout.swift IN.png OUT.png
import AppKit
import CoreImage
import Vision

let args = CommandLine.arguments
guard args.count == 3 else {
  FileHandle.standardError.write("usage: cutout.swift IN OUT.png\n".data(using: .utf8)!)
  exit(2)
}
guard let input = CIImage(contentsOf: URL(fileURLWithPath: args[1])) else {
  FileHandle.standardError.write("cannot read \(args[1])\n".data(using: .utf8)!)
  exit(1)
}
let request = VNGenerateForegroundInstanceMaskRequest()
let handler = VNImageRequestHandler(ciImage: input)
do {
  try handler.perform([request])
  guard let result = request.results?.first, !result.allInstances.isEmpty else {
    FileHandle.standardError.write("no person or subject found in \(args[1])\n".data(using: .utf8)!)
    exit(1)
  }
  let buffer = try result.generateMaskedImage(ofInstances: result.allInstances, from: handler,
                                              croppedToInstancesExtent: true)
  let image = CIImage(cvPixelBuffer: buffer)
  let context = CIContext()
  try context.writePNGRepresentation(of: image, to: URL(fileURLWithPath: args[2]), format: .RGBA8,
                                     colorSpace: CGColorSpace(name: CGColorSpace.sRGB)!)
} catch {
  FileHandle.standardError.write("cutout failed: \(error)\n".data(using: .utf8)!)
  exit(1)
}
