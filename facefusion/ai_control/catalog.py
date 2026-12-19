from typing import Any, Callable, Dict, List, Optional

import facefusion.choices as choices
from facefusion.filesystem import get_file_name, resolve_file_paths
from facefusion.processors.modules.age_modifier import choices as age_modifier_choices
from facefusion.processors.modules.background_remover import choices as background_remover_choices
from facefusion.processors.modules.deep_swapper import choices as deep_swapper_choices
from facefusion.processors.modules.expression_restorer import choices as expression_restorer_choices
from facefusion.processors.modules.face_debugger import choices as face_debugger_choices
from facefusion.processors.modules.face_editor import choices as face_editor_choices
from facefusion.processors.modules.face_enhancer import choices as face_enhancer_choices
from facefusion.processors.modules.face_swapper import choices as face_swapper_choices
from facefusion.processors.modules.frame_colorizer import choices as frame_colorizer_choices
from facefusion.processors.modules.frame_enhancer import choices as frame_enhancer_choices
from facefusion.processors.modules.lip_syncer import choices as lip_syncer_choices
from facefusion.uis.choices import preview_modes, preview_resolutions, webcam_modes, webcam_resolutions

UI_THEMES = [ 'dark', 'light' ]
UI_VIEWS = [ 'workspace', 'process', 'models', 'advanced', 'about' ]


ReadValue = Callable[[str], Any]
Feature = Dict[str, Any]

_ENCODERS : Optional[Dict[str, List[str]]] = None


def processor_names() -> List[str]:
	return [ get_file_name(path) for path in resolve_file_paths('facefusion/processors/modules') ]


def layout_names() -> List[str]:
	return [ get_file_name(path) for path in resolve_file_paths('facefusion/uis/layouts') ]


def encoder_set() -> Dict[str, List[str]]:
	global _ENCODERS

	if _ENCODERS is None:
		try:
			from facefusion.ffmpeg import get_available_encoder_set

			found = get_available_encoder_set()
			_ENCODERS =\
			{
				'audio': list(found.get('audio') or choices.output_audio_encoders),
				'video': list(found.get('video') or choices.output_video_encoders)
			}
		except Exception:
			_ENCODERS =\
			{
				'audio': list(choices.output_audio_encoders),
				'video': list(choices.output_video_encoders)
			}

	return _ENCODERS


def _feature(key : str, group : str, priority : str, kind : str, ui : str, cli : str, notes : str, **extra : Any) -> Feature:
	item : Feature =\
	{
		'key': key,
		'group': group,
		'priority': priority,
		'kind': kind,
		'storage': extra.pop('storage', 'state'),
		'ui': ui,
		'cli': cli,
		'notes': notes
	}
	item.update(extra)
	return item


def _editor(key : str, label : str, choice_name : str) -> Feature:
	return _feature(
		key,
		'face_editor',
		'P1',
		'number_enum',
		'facefusion/uis/components/face_editor_options.py',
		'--' + key.replace('_', '-'),
		label,
		choices = getattr(face_editor_choices, choice_name)
	)


def build_features() -> List[Feature]:
	detector = 'facefusion/uis/components/face_detector.py'
	selector = 'facefusion/uis/components/face_selector.py'
	masker = 'facefusion/uis/components/face_masker.py'
	output = 'facefusion/uis/components/output_options.py'
	features =\
	[
		_feature('command', 'session', 'P1', 'text', 'CLI', 'command', '当前命令名。MCP 独立进程启动后为 mcp；随 UI 启动时为 run。'),
		_feature('config_path', 'paths', 'P1', 'path', 'facefusion.ini', '--config-path', '配置文件路径。'),
		_feature('temp_path', 'paths', 'P1', 'path', 'facefusion/uis/components/temp_frame.py', '--temp-path', '临时帧目录。'),
		_feature('jobs_path', 'jobs', 'P0', 'path', 'facefusion/uis/components/job_manager.py', '--jobs-path', '任务目录，含 drafted/queued/completed/failed。'),
		_feature('source_paths', 'media', 'P0', 'path_list', 'facefusion/uis/components/source.py', '--source-paths', '源脸或源音频。换脸、对口型需要。', allow_empty = True),
		_feature('target_path', 'media', 'P0', 'path', 'facefusion/uis/components/target.py', '--target-path', '目标图片或视频。', allow_empty = True),
		_feature('target_paths', 'media', 'P0', 'path_list', 'facefusion/uis/components/target.py', 'UI batch targets', '批量目标图片或视频列表。', allow_empty = True),
		_feature('output_path', 'media', 'P0', 'path', 'facefusion/uis/components/output.py', '--output-path', '输出文件或目录。', allow_empty = True),
		_feature('source_pattern', 'batch', 'P1', 'text', 'CLI batch-run', '--source-pattern', '批量源通配。', allow_empty = True),
		_feature('target_pattern', 'batch', 'P1', 'text', 'CLI batch-run', '--target-pattern', '批量目标通配。', allow_empty = True),
		_feature('output_pattern', 'batch', 'P1', 'text', 'CLI batch-run', '--output-pattern', '批量输出模板，可用 index、source_name、target_name、target_extension。', allow_empty = True),
		_feature('download_providers', 'download', 'P1', 'enum_list', 'facefusion/uis/components/download.py', '--download-providers', '模型下载源顺序。', choices = choices.download_providers),
		_feature('download_scope', 'download', 'P1', 'enum', 'facefusion/uis/components/download.py', '--download-scope', 'lite 或 full。默认不真正下载。', choices = choices.download_scopes),
		_feature('benchmark_mode', 'benchmark', 'P2', 'enum', 'facefusion/uis/components/benchmark_options.py', '--benchmark-mode', '基准测试冷/热启动。', choices = choices.benchmark_modes),
		_feature('benchmark_resolutions', 'benchmark', 'P2', 'enum_list', 'facefusion/uis/components/benchmark_options.py', '--benchmark-resolutions', '基准分辨率。', choices = choices.benchmark_resolutions),
		_feature('benchmark_cycle_count', 'benchmark', 'P2', 'number_enum', 'facefusion/uis/components/benchmark_options.py', '--benchmark-cycle-count', '基准循环次数。', choices = choices.benchmark_cycle_count_range),
		_feature('face_detector_model', 'face_detector', 'P0', 'enum', detector, '--face-detector-model', '人脸检测模型。切换后若尺寸不合法会自动改到该模型最后一个尺寸。', choices = choices.face_detector_models),
		_feature('face_detector_size', 'face_detector', 'P0', 'enum', detector, '--face-detector-size', '检测尺寸，随模型变化。', choices_from = 'face_detector_size'),
		_feature('face_detector_margin', 'face_detector', 'P1', 'int_vector', detector, '--face-detector-margin', '检测边距，四元组上右下左。可传一个整数展开为四边。', choices = choices.face_detector_margin_range, length = 4),
		_feature('face_detector_angles', 'face_detector', 'P1', 'enum_list', detector, '--face-detector-angles', '检测角度。', choices = choices.face_detector_angles),
		_feature('face_detector_score', 'face_detector', 'P0', 'number_enum', detector, '--face-detector-score', '检测置信度。', choices = choices.face_detector_score_range),
		_feature('face_landmarker_model', 'face_landmarker', 'P1', 'enum', 'facefusion/uis/components/face_landmarker.py', '--face-landmarker-model', '关键点模型。', choices = choices.face_landmarker_models),
		_feature('face_landmarker_score', 'face_landmarker', 'P1', 'number_enum', 'facefusion/uis/components/face_landmarker.py', '--face-landmarker-score', '关键点置信度。', choices = choices.face_landmarker_score_range),
		_feature('face_selector_mode', 'face_selector', 'P0', 'enum', selector, '--face-selector-mode', '选脸模式。', choices = choices.face_selector_modes),
		_feature('face_selector_order', 'face_selector', 'P1', 'enum', selector, '--face-selector-order', '多脸排序。', choices = choices.face_selector_orders),
		_feature('face_selector_gender', 'face_selector', 'P1', 'enum', selector, '--face-selector-gender', '性别过滤。', choices = choices.face_selector_genders),
		_feature('face_selector_race', 'face_selector', 'P1', 'enum', selector, '--face-selector-race', '人种过滤。', choices = choices.face_selector_races),
		_feature('face_selector_age_start', 'face_selector', 'P1', 'number_enum', selector, '--face-selector-age-start', '年龄下限。', choices = choices.face_selector_age_range),
		_feature('face_selector_age_end', 'face_selector', 'P1', 'number_enum', selector, '--face-selector-age-end', '年龄上限。', choices = choices.face_selector_age_range),
		_feature('reference_face_position', 'face_selector', 'P1', 'int_open', selector, '--reference-face-position', '参考脸序号。', min = 0),
		_feature('reference_face_distance', 'face_selector', 'P1', 'number_enum', selector, '--reference-face-distance', '参考脸距离阈值。', choices = choices.reference_face_distance_range),
		_feature('reference_frame_number', 'face_selector', 'P1', 'int_open', selector, '--reference-frame-number', '参考帧。预览帧会同步写入此键。', min = 0),
		_feature('face_tracker_score', 'face_tracker', 'P1', 'number_enum', 'facefusion/uis/components/face_tracker.py', '--face-tracker-score', '跟踪阈值。', choices = choices.face_tracker_score_range),
		_feature('face_occluder_model', 'face_masker', 'P1', 'enum', masker, '--face-occluder-model', '遮挡模型。', choices = choices.face_occluder_models),
		_feature('face_parser_model', 'face_masker', 'P1', 'enum', masker, '--face-parser-model', '区域解析模型。', choices = choices.face_parser_models),
		_feature('face_mask_types', 'face_masker', 'P1', 'enum_list', masker, '--face-mask-types', '遮罩类型。', choices = choices.face_mask_types),
		_feature('face_mask_areas', 'face_masker', 'P1', 'enum_list', masker, '--face-mask-areas', '区域遮罩。', choices = choices.face_mask_areas),
		_feature('face_mask_regions', 'face_masker', 'P1', 'enum_list', masker, '--face-mask-regions', '解析区域。', choices = choices.face_mask_regions),
		_feature('face_mask_blur', 'face_masker', 'P1', 'number_enum', masker, '--face-mask-blur', '遮罩模糊。', choices = choices.face_mask_blur_range),
		_feature('face_mask_padding', 'face_masker', 'P1', 'int_vector', masker, '--face-mask-padding', '遮罩边距，四元组上右下左。', choices = choices.face_mask_padding_range, length = 4),
		_feature('voice_extractor_model', 'voice', 'P1', 'enum', 'facefusion/uis/components/voice_extractor.py', '--voice-extractor-model', '人声分离模型。', choices = choices.voice_extractor_models),
		_feature('trim_frame_start', 'frames', 'P1', 'int_open', 'facefusion/uis/components/trim_frame.py', '--trim-frame-start', '裁剪起始帧。', min = 0, allow_none = True),
		_feature('trim_frame_end', 'frames', 'P1', 'int_open', 'facefusion/uis/components/trim_frame.py', '--trim-frame-end', '裁剪结束帧。', min = 0, allow_none = True),
		_feature('temp_frame_format', 'frames', 'P1', 'enum', 'facefusion/uis/components/temp_frame.py', '--temp-frame-format', '临时帧格式。', choices = choices.temp_frame_formats),
		_feature('temp_pixel_format', 'frames', 'P1', 'enum', 'facefusion/uis/components/temp_frame.py', '--temp-pixel-format', '临时像素格式。', choices = choices.temp_pixel_formats),
		_feature('target_frame_amount', 'frames', 'P2', 'number_enum', 'CLI', '--target-frame-amount', '帧分配数量。', choices = choices.target_frame_amount_range),
		_feature('output_image_quality', 'output', 'P1', 'number_enum', output, '--output-image-quality', '图片质量。', choices = choices.output_image_quality_range),
		_feature('output_image_scale', 'output', 'P1', 'number_enum', output, '--output-image-scale', '图片缩放。', choices = choices.output_image_scale_range),
		_feature('output_audio_encoder', 'output', 'P1', 'enum', output, '--output-audio-encoder', '音频编码器，取本机 ffmpeg 可用项。', choices_from = 'audio_encoders'),
		_feature('output_audio_quality', 'output', 'P1', 'number_enum', output, '--output-audio-quality', '音频质量。', choices = choices.output_audio_quality_range),
		_feature('output_audio_volume', 'output', 'P1', 'number_enum', output, '--output-audio-volume', '音量。', choices = choices.output_audio_volume_range),
		_feature('output_video_encoder', 'output', 'P1', 'enum', output, '--output-video-encoder', '视频编码器，取本机 ffmpeg 可用项。', choices_from = 'video_encoders'),
		_feature('output_video_preset', 'output', 'P1', 'enum', output, '--output-video-preset', '视频预设。', choices = choices.output_video_presets),
		_feature('output_video_quality', 'output', 'P1', 'number_enum', output, '--output-video-quality', '视频质量。', choices = choices.output_video_quality_range),
		_feature('output_video_scale', 'output', 'P1', 'number_enum', output, '--output-video-scale', '视频缩放。', choices = choices.output_video_scale_range),
		_feature('output_video_fps', 'output', 'P1', 'float_open', output, '--output-video-fps', '输出帧率。空值表示沿用目标视频。', min = 0, allow_none = True),
		_feature('workflow_mode', 'workflow', 'P0', 'enum', 'facefusion/uis/components/workflow.py', '--workflow-mode', 'auto、image-to-image、image-to-video。', choices = choices.workflow_modes),
		_feature('workflow_strategy', 'workflow', 'P1', 'enum', 'facefusion/uis/components/workflow.py', '--workflow-strategy', 'disk 或 memory。', choices = choices.workflow_strategies),
		_feature('processors', 'processors', 'P0', 'enum_list', 'facefusion/uis/components/processors.py', '--processors', '处理器顺序。不允许空列表和重复。', choices_from = 'processors'),
		_feature('open_browser', 'ui', 'P2', 'bool', 'CLI', '--open-browser', '启动 UI 时是否打开浏览器。'),
		_feature('ui_layouts', 'ui', 'P1', 'enum_list', 'facefusion/uis/layouts', '--ui-layouts', 'UI 布局模块。', choices_from = 'layouts'),
		_feature('ui_workflow', 'ui', 'P1', 'enum', 'facefusion/uis/components/ui_workflow.py', '--ui-workflow', '即时运行、任务运行或任务管理。', choices = choices.ui_workflows),
		_feature('execution_device_ids', 'execution', 'P1', 'int_list', 'facefusion/uis/components/execution.py', '--execution-device-ids', '设备编号列表。', min = 0),
		_feature('execution_providers', 'execution', 'P0', 'enum_list', 'facefusion/uis/components/execution.py', '--execution-providers', '本机可用的推理后端。', choices_from = 'execution_providers'),
		_feature('execution_thread_count', 'execution', 'P1', 'number_enum', 'facefusion/uis/components/execution_thread_count.py', '--execution-thread-count', '线程数。', choices = choices.execution_thread_count_range),
		_feature('video_memory_strategy', 'memory', 'P1', 'enum', 'facefusion/uis/components/memory.py', '--video-memory-strategy', '显存策略。', choices = choices.video_memory_strategies),
		_feature('log_level', 'system', 'P1', 'enum', 'facefusion/uis/components/terminal.py', '--log-level', '日志级别。', choices = choices.log_levels),
		_feature('language', 'system', 'P0', 'enum', 'facefusion/uis/components/language.py', '--language', '界面语言。接口只改状态和翻译器，不重启进程。', choices = choices.languages),
		_feature('halt_on_error', 'jobs', 'P1', 'bool', 'CLI', '--halt-on-error', '批量任务遇错即停。'),
		_feature('job_id', 'jobs', 'P1', 'text', 'facefusion/uis/components/job_manager.py', 'job-create 等', '最近一次任务命令使用的 id。真正的任务文件由任务工具读写。', allow_empty = True),
		_feature('job_status', 'jobs', 'P1', 'enum', 'facefusion/uis/components/job_list.py', 'job-list', '任务列表过滤状态。', choices = choices.job_statuses),
		_feature('step_index', 'jobs', 'P1', 'int_open', 'facefusion/uis/components/job_manager.py', 'job-remove-step 等', '步骤下标。', min = 0),
		_feature('age_modifier_model', 'age_modifier', 'P1', 'enum', 'facefusion/uis/components/age_modifier_options.py', '--age-modifier-model', '年龄模型。', choices = age_modifier_choices.age_modifier_models),
		_feature('age_modifier_direction', 'age_modifier', 'P1', 'number_enum', 'facefusion/uis/components/age_modifier_options.py', '--age-modifier-direction', '变老变年轻方向。', choices = age_modifier_choices.age_modifier_direction_range),
		_feature('background_remover_model', 'background_remover', 'P1', 'enum', 'facefusion/uis/components/background_remover_options.py', '--background-remover-model', '抠图模型。', choices = background_remover_choices.background_remover_models),
		_feature('background_remover_fill_color', 'background_remover', 'P1', 'int_vector', 'facefusion/uis/components/background_remover_options.py', '--background-remover-fill-color', '填充色 RGBA。', choices = background_remover_choices.background_remover_color_range, length = 4),
		_feature('background_remover_despill_color', 'background_remover', 'P1', 'int_vector', 'facefusion/uis/components/background_remover_options.py', '--background-remover-despill-color', '去溢色 RGBA。', choices = background_remover_choices.background_remover_color_range, length = 4),
		_feature('deep_swapper_model', 'deep_swapper', 'P1', 'enum', 'facefusion/uis/components/deep_swapper_options.py', '--deep-swapper-model', '免源脸模型。', choices = deep_swapper_choices.deep_swapper_models),
		_feature('deep_swapper_morph', 'deep_swapper', 'P1', 'number_enum', 'facefusion/uis/components/deep_swapper_options.py', '--deep-swapper-morph', '融合强度。', choices = deep_swapper_choices.deep_swapper_morph_range),
		_feature('expression_restorer_model', 'expression_restorer', 'P1', 'enum', 'facefusion/uis/components/expression_restorer_options.py', '--expression-restorer-model', '表情恢复模型。', choices = expression_restorer_choices.expression_restorer_models),
		_feature('expression_restorer_factor', 'expression_restorer', 'P1', 'number_enum', 'facefusion/uis/components/expression_restorer_options.py', '--expression-restorer-factor', '恢复强度。', choices = expression_restorer_choices.expression_restorer_factor_range),
		_feature('expression_restorer_areas', 'expression_restorer', 'P1', 'enum_list', 'facefusion/uis/components/expression_restorer_options.py', '--expression-restorer-areas', '恢复区域。', choices = expression_restorer_choices.expression_restorer_areas),
		_feature('face_debugger_items', 'face_debugger', 'P1', 'enum_list', 'facefusion/uis/components/face_debugger_options.py', '--face-debugger-items', '调试叠加项。', choices = face_debugger_choices.face_debugger_items),
		_feature('face_editor_model', 'face_editor', 'P1', 'enum', 'facefusion/uis/components/face_editor_options.py', '--face-editor-model', '表情编辑模型。', choices = face_editor_choices.face_editor_models),
		_editor('face_editor_eyebrow_direction', '眉毛方向', 'face_editor_eyebrow_direction_range'),
		_editor('face_editor_eye_gaze_horizontal', '视线水平', 'face_editor_eye_gaze_horizontal_range'),
		_editor('face_editor_eye_gaze_vertical', '视线垂直', 'face_editor_eye_gaze_vertical_range'),
		_editor('face_editor_eye_open_ratio', '睁眼', 'face_editor_eye_open_ratio_range'),
		_editor('face_editor_lip_open_ratio', '张嘴', 'face_editor_lip_open_ratio_range'),
		_editor('face_editor_mouth_grim', '撇嘴', 'face_editor_mouth_grim_range'),
		_editor('face_editor_mouth_pout', '嘟嘴', 'face_editor_mouth_pout_range'),
		_editor('face_editor_mouth_purse', '抿嘴', 'face_editor_mouth_purse_range'),
		_editor('face_editor_mouth_smile', '微笑', 'face_editor_mouth_smile_range'),
		_editor('face_editor_mouth_position_horizontal', '嘴水平位置', 'face_editor_mouth_position_horizontal_range'),
		_editor('face_editor_mouth_position_vertical', '嘴垂直位置', 'face_editor_mouth_position_vertical_range'),
		_editor('face_editor_head_pitch', '抬头低头', 'face_editor_head_pitch_range'),
		_editor('face_editor_head_yaw', '转头', 'face_editor_head_yaw_range'),
		_editor('face_editor_head_roll', '歪头', 'face_editor_head_roll_range'),
		_feature('face_enhancer_model', 'face_enhancer', 'P1', 'enum', 'facefusion/uis/components/face_enhancer_options.py', '--face-enhancer-model', '人脸增强模型。', choices = face_enhancer_choices.face_enhancer_models),
		_feature('face_enhancer_blend', 'face_enhancer', 'P1', 'number_enum', 'facefusion/uis/components/face_enhancer_options.py', '--face-enhancer-blend', '增强混合。', choices = face_enhancer_choices.face_enhancer_blend_range),
		_feature('face_enhancer_weight', 'face_enhancer', 'P1', 'number_enum', 'facefusion/uis/components/face_enhancer_options.py', '--face-enhancer-weight', '增强权重。', choices = face_enhancer_choices.face_enhancer_weight_range),
		_feature('face_swapper_model', 'face_swapper', 'P0', 'enum', 'facefusion/uis/components/face_swapper_options.py', '--face-swapper-model', '换脸模型。切换后像素提升不合法时改为该模型第一档。', choices = face_swapper_choices.face_swapper_models),
		_feature('face_swapper_pixel_boost', 'face_swapper', 'P0', 'enum', 'facefusion/uis/components/face_swapper_options.py', '--face-swapper-pixel-boost', '像素提升，随换脸模型变化。', choices_from = 'face_swapper_pixel_boost'),
		_feature('face_swapper_weight', 'face_swapper', 'P0', 'number_enum', 'facefusion/uis/components/face_swapper_options.py', '--face-swapper-weight', '换脸权重。', choices = face_swapper_choices.face_swapper_weight_range),
		_feature('frame_colorizer_model', 'frame_colorizer', 'P1', 'enum', 'facefusion/uis/components/frame_colorizer_options.py', '--frame-colorizer-model', '上色模型。', choices = frame_colorizer_choices.frame_colorizer_models),
		_feature('frame_colorizer_size', 'frame_colorizer', 'P1', 'enum', 'facefusion/uis/components/frame_colorizer_options.py', '--frame-colorizer-size', '上色尺寸。', choices = frame_colorizer_choices.frame_colorizer_sizes),
		_feature('frame_colorizer_blend', 'frame_colorizer', 'P1', 'number_enum', 'facefusion/uis/components/frame_colorizer_options.py', '--frame-colorizer-blend', '上色混合。', choices = frame_colorizer_choices.frame_colorizer_blend_range),
		_feature('frame_enhancer_model', 'frame_enhancer', 'P1', 'enum', 'facefusion/uis/components/frame_enhancer_options.py', '--frame-enhancer-model', '画面增强模型。', choices = frame_enhancer_choices.frame_enhancer_models),
		_feature('frame_enhancer_blend', 'frame_enhancer', 'P1', 'number_enum', 'facefusion/uis/components/frame_enhancer_options.py', '--frame-enhancer-blend', '画面增强混合。', choices = frame_enhancer_choices.frame_enhancer_blend_range),
		_feature('lip_syncer_model', 'lip_syncer', 'P1', 'enum', 'facefusion/uis/components/lip_syncer_options.py', '--lip-syncer-model', '对口型模型。', choices = lip_syncer_choices.lip_syncer_models),
		_feature('lip_syncer_weight', 'lip_syncer', 'P1', 'number_enum', 'facefusion/uis/components/lip_syncer_options.py', '--lip-syncer-weight', '对口型权重。', choices = lip_syncer_choices.lip_syncer_weight_range),
		_feature('ui_theme', 'ui', 'P1', 'enum', 'facefusion/uis/components/theme.py', 'facefusion.ini [uis] ui_theme', 'dark 或 light。默认只改会话；persist 才写 ini。', storage = 'session', choices = UI_THEMES),
		_feature('ui_view', 'ui', 'P1', 'enum', 'facefusion/uis/components/shell_nav.py', 'facefusion.ini [uis] ui_view', '壳层分页。不热切换已打开的 Gradio 标签。', storage = 'session', choices = UI_VIEWS),
		_feature('show_guide', 'ui', 'P2', 'bool', 'facefusion/uis/layouts/default.py', 'facefusion.ini [uis] show_guide', '是否显示引导。只存在会话中。', storage = 'session'),
		_feature('preview_mode', 'preview', 'P1', 'enum', 'facefusion/uis/components/preview_options.py', 'UI', '预览模式。不渲染帧。', storage = 'session', choices = preview_modes),
		_feature('preview_resolution', 'preview', 'P1', 'enum', 'facefusion/uis/components/preview_options.py', 'UI', '预览分辨率。', storage = 'session', choices = preview_resolutions),
		_feature('preview_frame', 'preview', 'P1', 'int_open', 'facefusion/uis/components/preview_options.py', '--reference-frame-number', '预览帧，同时写入 reference_frame_number。', storage = 'session', min = 0),
		_feature('webcam_device_id', 'webcam', 'P2', 'text', 'facefusion/uis/components/webcam_options.py', 'UI', '摄像头编号。接口不主动扫描设备。', storage = 'session', allow_empty = True),
		_feature('webcam_mode', 'webcam', 'P2', 'enum', 'facefusion/uis/components/webcam_options.py', 'UI', '摄像头模式。不在此启动推流。', storage = 'session', choices = webcam_modes),
		_feature('webcam_resolution', 'webcam', 'P2', 'enum', 'facefusion/uis/components/webcam_options.py', 'UI', '摄像头分辨率。', storage = 'session', choices = webcam_resolutions),
		_feature('webcam_fps', 'webcam', 'P2', 'int_open', 'facefusion/uis/components/webcam_options.py', 'UI', '摄像头帧率。', storage = 'session', min = 1, max = 30)
	]
	return features


FEATURES : List[Feature] = build_features()
FEATURE_MAP : Dict[str, Feature] = { feature['key'] : feature for feature in FEATURES }


def get_feature(key : str) -> Optional[Feature]:
	return FEATURE_MAP.get(key)


def choice_values(feature : Feature, read_value : ReadValue) -> List[Any]:
	source = feature.get('choices_from')

	if source == 'face_detector_size':
		model = read_value('face_detector_model') or 'yolo_face'
		return list(choices.face_detector_set.get(model) or [])

	if source == 'face_swapper_pixel_boost':
		model = read_value('face_swapper_model') or 'hyperswap_1a_256'
		return list(face_swapper_choices.face_swapper_set.get(model) or [])

	if source == 'processors':
		return processor_names()

	if source == 'layouts':
		return layout_names()

	if source == 'execution_providers':
		from facefusion.execution import get_available_execution_providers

		return list(get_available_execution_providers())

	if source == 'audio_encoders':
		return list(encoder_set().get('audio') or [])

	if source == 'video_encoders':
		return list(encoder_set().get('video') or [])

	return list(feature.get('choices') or [])


def serialize_choices(values : List[Any], full : bool) -> Any:
	if not values:
		return []

	numeric = all(isinstance(item, (int, float)) and not isinstance(item, bool) for item in values)

	if numeric and len(values) > 48:
		step = values[1] - values[0] if len(values) > 1 else None

		if isinstance(step, float):
			step = round(step, 2)

		return\
		{
			'min': values[0],
			'max': values[-1],
			'step': step,
			'count': len(values)
		}

	if not full and len(values) > 24:
		return\
		{
			'count': len(values),
			'preview': values[:8]
		}

	return values


def public_feature(feature : Feature, read_value : ReadValue, full_choices : bool = False) -> Dict[str, Any]:
	item =\
	{
		'key': feature['key'],
		'group': feature['group'],
		'priority': feature['priority'],
		'kind': feature['kind'],
		'storage': feature['storage'],
		'ui': feature['ui'],
		'cli': feature['cli'],
		'notes': feature['notes']
	}

	if feature['kind'] in [ 'enum', 'enum_list', 'number_enum' ] or feature.get('choices') is not None or feature.get('choices_from'):
		item['choices'] = serialize_choices(choice_values(feature, read_value), full_choices)

	if 'min' in feature:
		item['min'] = feature['min']

	if 'max' in feature:
		item['max'] = feature['max']

	if feature.get('allow_none'):
		item['allow_none'] = True

	if feature.get('allow_empty'):
		item['allow_empty'] = True

	if feature.get('length'):
		item['length'] = feature['length']

	return item
