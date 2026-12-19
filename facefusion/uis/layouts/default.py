import gradio

from facefusion import state_manager, translator
from facefusion.uis.components import about, age_modifier_options, background_remover_options, deep_swapper_options, download, execution, execution_thread_count, expression_restorer_options, face_debugger_options, face_detector, face_editor_options, face_enhancer_options, face_landmarker, face_masker, face_selector, face_swapper_options, face_tracker, frame_colorizer_options, frame_enhancer_options, instant_runner, job_manager, job_runner, lip_syncer_options, memory, output, output_options, panel_layout, preview, preview_options, processors, shell_nav, source, target, temp_frame, terminal, trim_frame, tutorial, ui_workflow, voice_extractor, workflow


def pre_check() -> bool:
	return True


def render() -> gradio.Blocks:
	current_view = shell_nav.read_ui_view()

	with gradio.Blocks() as layout:
		with gradio.Column(elem_classes = [ 'default-layout', 'shell' ]):
			with gradio.Column(elem_classes = [ 'shell-sticky' ]):
				about.render()
				shell_nav.render(current_view)
				with gradio.Column(elem_classes = [ 'shell-status' ]):
					download.render_status()

			view_columns = []

			with gradio.Column(visible = True, elem_id = 'shell-view-workspace', elem_classes = shell_nav.view_classes('workspace', current_view == 'workspace')) as workspace_column:
				render_workspace()
			view_columns.append(workspace_column)

			with gradio.Column(visible = True, elem_id = 'shell-view-process', elem_classes = shell_nav.view_classes('process', current_view == 'process')) as process_column:
				render_process()
			view_columns.append(process_column)

			with gradio.Column(visible = True, elem_id = 'shell-view-models', elem_classes = shell_nav.view_classes('models', current_view == 'models')) as models_column:
				render_models()
			view_columns.append(models_column)

			with gradio.Column(visible = True, elem_id = 'shell-view-advanced', elem_classes = shell_nav.view_classes('advanced', current_view == 'advanced')) as advanced_column:
				render_advanced()
			view_columns.append(advanced_column)

			with gradio.Column(visible = True, elem_id = 'shell-view-about', elem_classes = shell_nav.view_classes('about', current_view == 'about')) as about_column:
				render_about()
			view_columns.append(about_column)

			shell_nav.register_views(view_columns)

	return layout


def render_workspace() -> None:
	gradio.Markdown(
		value = translator.get('uis.shell_workspace_hint'),
		elem_classes = [ 'shell-hint' ]
	)
	with gradio.Row(elem_classes = [ 'shell-workspace-grid' ], equal_height = False):
		with gradio.Column(scale = 5, min_width = 240, elem_classes = [ 'shell-pane' ]):
			gradio.Markdown(
				value = '**' + translator.get('uis.shell_pane_media') + '**',
				elem_classes = [ 'shell-pane-title' ]
			)
			tutorial.render()
			with panel_layout.section('source'):
				source.render()
			with panel_layout.section('target'):
				target.render()
			with panel_layout.section('output'):
				output.render()
			with gradio.Accordion(label = translator.get('uis.shell_terminal_accordion'), open = False):
				terminal.render()
		with gradio.Column(scale = 6, min_width = 280, elem_classes = [ 'shell-pane' ]):
			gradio.Markdown(
				value = '**' + translator.get('uis.shell_pane_preview') + '**',
				elem_classes = [ 'shell-pane-title' ]
			)
			preview.render()
			panel_layout.render_dock()
			with panel_layout.section('preview_options', dockable = True):
				preview_options.render()
			with panel_layout.section('face_selector', dockable = True):
				face_selector.render()
		with gradio.Column(scale = 0, min_width = 280, elem_id = 'shell-job-panel', elem_classes = [ 'shell-pane', 'shell-job-panel' ]):
			gradio.Markdown(
				value = '**' + translator.get('uis.shell_pane_jobs') + '**',
				elem_classes = [ 'shell-pane-title' ]
			)
			with panel_layout.section('ui_workflow'):
				ui_workflow.render()
			with panel_layout.section('instant_runner'):
				instant_runner.render()
			with panel_layout.section('job_runner'):
				job_runner.render()
			with panel_layout.section('job_manager'):
				job_manager.render()


def render_process() -> None:
	gradio.Markdown(
		value = translator.get('uis.shell_process_hint'),
		elem_classes = [ 'shell-hint' ]
	)
	with gradio.Row(elem_classes = [ 'shell-split' ], equal_height = False):
		with gradio.Column(scale = 4, elem_classes = [ 'shell-pane' ]):
			gradio.Markdown(
				value = '**' + translator.get('uis.shell_pane_steps') + '**',
				elem_classes = [ 'shell-pane-title' ]
			)
			with panel_layout.section('processors', dockable = True, default_open = True):
				processors.render()
		with gradio.Column(scale = 6, elem_classes = [ 'shell-pane' ]):
			gradio.Markdown(
				value = '**' + translator.get('uis.shell_pane_options') + '**',
				elem_classes = [ 'shell-pane-title' ]
			)
			with panel_layout.section('age_modifier', dockable = True, follows_processors = True):
				age_modifier_options.render()
			with panel_layout.section('background_remover', dockable = True, follows_processors = True):
				background_remover_options.render()
			with panel_layout.section('deep_swapper', dockable = True, follows_processors = True):
				deep_swapper_options.render()
			with panel_layout.section('expression_restorer', dockable = True, follows_processors = True):
				expression_restorer_options.render()
			with panel_layout.section('face_debugger', dockable = True, follows_processors = True):
				face_debugger_options.render()
			with panel_layout.section('face_editor', dockable = True, follows_processors = True):
				face_editor_options.render()
			with panel_layout.section('face_enhancer', dockable = True, follows_processors = True):
				face_enhancer_options.render()
			with panel_layout.section('face_swapper', dockable = True, follows_processors = True):
				face_swapper_options.render()
			with panel_layout.section('frame_colorizer', dockable = True, follows_processors = True):
				frame_colorizer_options.render()
			with panel_layout.section('frame_enhancer', dockable = True, follows_processors = True):
				frame_enhancer_options.render()
			with panel_layout.section('lip_syncer', dockable = True, follows_processors = True):
				lip_syncer_options.render()
			with panel_layout.section('voice_extractor', dockable = True, follows_processors = True):
				voice_extractor.render()


def render_models() -> None:
	gradio.Markdown(
		value = translator.get('uis.shell_models_hint'),
		elem_classes = [ 'shell-hint' ]
	)
	with gradio.Column(elem_classes = [ 'shell-pane', 'shell-pane-narrow' ]):
		download.render_status()
		with panel_layout.section('download_tools', default_open = True):
			download.render(include_status = False)


def render_advanced() -> None:
	gradio.Markdown(
		value = translator.get('uis.shell_advanced_hint'),
		elem_classes = [ 'shell-hint' ]
	)
	with gradio.Row(elem_classes = [ 'shell-split' ], equal_height = False):
		with gradio.Column(scale = 5, elem_classes = [ 'shell-pane' ]):
			gradio.Markdown(
				value = '**' + translator.get('uis.shell_pane_runtime') + '**',
				elem_classes = [ 'shell-pane-title' ]
			)
			with panel_layout.section('workflow', dockable = True):
				workflow.render()
			with panel_layout.section('execution', dockable = True):
				execution.render()
			with panel_layout.section('execution_thread_count', dockable = True):
				execution_thread_count.render()
			with panel_layout.section('memory', dockable = True):
				memory.render()
			with panel_layout.section('temp_frame', dockable = True):
				temp_frame.render()
			with panel_layout.section('output_options', dockable = True):
				output_options.render()
		with gradio.Column(scale = 5, elem_classes = [ 'shell-pane' ]):
			gradio.Markdown(
				value = '**' + translator.get('uis.shell_pane_face') + '**',
				elem_classes = [ 'shell-pane-title' ]
			)
			with panel_layout.section('trim_frame', dockable = True):
				trim_frame.render()
			with panel_layout.section('face_tracker', dockable = True):
				face_tracker.render()
			with panel_layout.section('face_masker', dockable = True):
				face_masker.render()
			with panel_layout.section('face_detector', dockable = True):
				face_detector.render()
			with panel_layout.section('face_landmarker', dockable = True):
				face_landmarker.render()


def render_about() -> None:
	with gradio.Column(elem_classes = [ 'shell-pane', 'shell-pane-narrow' ]):
		with panel_layout.section('about_page', default_open = True):
			about.render_page()


def listen() -> None:
	about.listen()
	shell_nav.listen()
	tutorial.listen()
	processors.listen()
	age_modifier_options.listen()
	background_remover_options.listen()
	deep_swapper_options.listen()
	expression_restorer_options.listen()
	face_debugger_options.listen()
	face_editor_options.listen()
	face_enhancer_options.listen()
	face_swapper_options.listen()
	frame_colorizer_options.listen()
	frame_enhancer_options.listen()
	lip_syncer_options.listen()
	execution.listen()
	execution_thread_count.listen()
	download.listen()
	memory.listen()
	temp_frame.listen()
	output_options.listen()
	source.listen()
	target.listen()
	output.listen()
	instant_runner.listen()
	job_runner.listen()
	job_manager.listen()
	terminal.listen()
	preview.listen()
	preview_options.listen()
	trim_frame.listen()
	face_selector.listen()
	face_tracker.listen()
	face_masker.listen()
	face_detector.listen()
	face_landmarker.listen()
	voice_extractor.listen()
	workflow.listen()
	panel_layout.listen()


def run(ui : gradio.Blocks) -> None:
	from os.path import dirname

	from facefusion.ai_control.docs import canonical_markdown_path

	ui.launch(
		favicon_path = 'facefusion.ico',
		inbrowser = state_manager.get_item('open_browser'),
		allowed_paths = [ dirname(canonical_markdown_path()) ]
	)
