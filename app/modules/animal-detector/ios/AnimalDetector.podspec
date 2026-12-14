Pod::Spec.new do |s|
  s.name           = 'AnimalDetector'
  s.version        = '0.1.0'
  s.summary        = 'Apple Vision animal detection for Mochi Defender'
  s.author         = 'Mochi Defender'
  s.homepage       = 'https://github.com/maxKciw/mochi-defender'
  s.license        = 'MIT'
  s.platforms      = { :ios => '15.1' }
  s.source         = { git: '' }
  s.static_framework = true
  s.dependency 'ExpoModulesCore'
  s.source_files = '**/*.{h,m,swift}'
end
