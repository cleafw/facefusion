from facefusion.types import Locales

LOCALES : Locales =\
{
	'en':
	{
		'help':
		{
			'model': 'choose the model responsible for swapping the face',
			'pixel_boost': 'choose the pixel boost resolution for the face swapper',
			'weight': 'specify the degree of weight applied to the face',
			'models':
			{
				'alphaface_256': 'Newer swapper. Quality tends to be medium-high, with VRAM similar to other 256 models. The license is non-commercial.',
				'blendswap_256': 'Softer mix of the source and target faces. Medium speed. Try it when a hard swap looks too strong.',
				'ghost_1_256': 'The lighter Ghost model. Faster, with milder likeness. Useful for a quick look.',
				'ghost_2_256': 'More detail than Ghost 1, and a bit slower and heavier on VRAM.',
				'ghost_3_256': 'The Ghost model aimed at stronger likeness. Slower and heavier than Ghost 1.',
				'hififace_unofficial_256': 'Unofficial HiFiFace weights. Can look detailed, but it is slower, uses more VRAM, and varies by face.',
				'hyperswap_1a_256': 'Default. Balanced speed and likeness, moderate VRAM. Start here.',
				'hyperswap_1b_256': 'Another HyperSwap variant. Speed and VRAM are close to 1a. Likeness can differ, so try it when 1a looks off.',
				'hyperswap_1c_256': 'Another HyperSwap variant. Cost is close to 1a and 1b. Compare it when you want a different likeness.',
				'inswapper_128': 'Classic swapper. Fast and light on VRAM. Native resolution is lower. Raise pixel boost if you need more detail.',
				'inswapper_128_fp16': 'Half-precision inswapper. Usually faster and lighter on VRAM, with a possible quality drop depending on the GPU.',
				'simswap_256': 'Everyday swap. Medium speed and VRAM, stable look. Detail is often below newer HyperSwap.',
				'simswap_unofficial_512': 'Higher-resolution SimSwap. Sharper, slower, and heavier on VRAM than simswap_256.',
				'uniface_256': 'General-purpose swap. Medium speed and VRAM. Compare it with the default when likeness is off.'
			},
			'model_notes':
			{
				'alphaface_256': 'newer, medium-high quality, non-commercial',
				'blendswap_256': 'softer mix, use if a hard swap looks too strong',
				'ghost_1_256': 'faster, milder likeness',
				'ghost_2_256': 'more detail than Ghost 1, a bit slower',
				'ghost_3_256': 'stronger likeness, slower and heavier',
				'hififace_unofficial_256': 'can look detailed, slower and less stable',
				'hyperswap_1a_256': 'default, balanced speed and likeness',
				'hyperswap_1b_256': 'close to 1a, likeness may differ',
				'hyperswap_1c_256': 'close to 1a/1b, for comparison',
				'inswapper_128': 'fast and light, lower native detail',
				'inswapper_128_fp16': 'faster and lighter, quality may drop',
				'simswap_256': 'stable everyday swap, less detail',
				'simswap_unofficial_512': 'sharper, slower, heavier VRAM',
				'uniface_256': 'general swap, compare if default looks off'
			}
		},
		'uis':
		{
			'model_dropdown': 'FACE SWAPPER MODEL',
			'model_dropdown_info': 'Open the list to see each model and its tradeoff. Keep the default if you are unsure.',
			'pixel_boost_dropdown': 'FACE SWAPPER PIXEL BOOST',
			'pixel_boost_dropdown_info': 'Raises swap detail. Larger is slower and uses more VRAM.',
			'weight_slider': 'FACE SWAPPER WEIGHT',
			'weight_slider_info': '0.5 is the standard swap. Moving away from it mixes source and target identity. Leave it unless likeness looks wrong.'
		}
	},
	'zh':
	{
		'help':
		{
			'model': '选择用于换脸的模型',
			'pixel_boost': '选择换脸像素增强分辨率',
			'weight': '指定应用于人脸的权重',
			'models':
			{
				'alphaface_256': '较新的换脸模型。画质倾向中高，显存和其他 256 模型接近。许可证为非商用。',
				'blendswap_256': '源脸和目标脸混合得更柔和。速度中等。硬换的痕迹太重时可以试。',
				'ghost_1_256': 'Ghost 系列里更轻的一档。速度较快，相似度一般，适合先看效果。',
				'ghost_2_256': '比 Ghost 1 更重细节，速度和显存也会上去一点。',
				'ghost_3_256': 'Ghost 系列里更强调相似度的一档，比 Ghost 1 更慢、更占显存。',
				'hififace_unofficial_256': '非官方 HiFiFace。可能更细，但更慢、更占显存，效果因脸而异。',
				'hyperswap_1a_256': '默认推荐。速度和像不像比较均衡，显存占用中等。第一次换脸先用它。',
				'hyperswap_1b_256': 'HyperSwap 的另一档。速度和显存接近 1a，相似度可能不同。1a 不像再试这个。',
				'hyperswap_1c_256': 'HyperSwap 的另一档。耗时和显存与 1a、1b 接近，适合对比哪张更像。',
				'inswapper_128': '经典换脸模型。速度快、显存占用低。原生分辨率较低，需要更清晰时再提高像素增强。',
				'inswapper_128_fp16': 'inswapper 的半精度版。通常更快、更省显存，画质可能略差，取决于显卡。',
				'simswap_256': '日常换脸。速度和显存中等，观感稳定。细节往往不如较新的 HyperSwap。',
				'simswap_unofficial_512': '更高分辨率的 SimSwap。更清晰，也更慢、更占显存。',
				'uniface_256': '通用换脸。速度和显存中等。默认模型不像时可以换这个对比。'
			},
			'model_notes':
			{
				'alphaface_256': '较新，画质中高，非商用',
				'blendswap_256': '混合更柔，硬换太重时用',
				'ghost_1_256': '更快，相似度一般',
				'ghost_2_256': '细节多于 Ghost 1，稍慢',
				'ghost_3_256': '更像，更慢更占显存',
				'hififace_unofficial_256': '可能更细，更慢且不稳',
				'hyperswap_1a_256': '默认推荐，速度与相似度均衡',
				'hyperswap_1b_256': '接近 1a，相似度可能不同',
				'hyperswap_1c_256': '接近 1a/1b，用来对比',
				'inswapper_128': '快且省显存，原生更糊',
				'inswapper_128_fp16': '更快更省，画质可能略差',
				'simswap_256': '日常稳定，细节一般',
				'simswap_unofficial_512': '更清晰，更慢更占显存',
				'uniface_256': '通用换脸，默认不像时对比'
			}
		},
		'uis':
		{
			'model_dropdown': '换脸模型',
			'model_dropdown_info': '点开列表就能看到每个模型后面的优劣。不确定时保持默认。',
			'pixel_boost_dropdown': '换脸像素增强',
			'pixel_boost_dropdown_info': '提高换脸清晰度。越大越慢，也越占显存。',
			'weight_slider': '换脸权重',
			'weight_slider_info': '0.5 是标准换脸。离开 0.5 会改变源脸和目标脸的混合，不确定就保持默认。'
		}
	}
}
