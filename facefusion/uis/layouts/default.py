import gradio

from facefusion import state_manager, translator
from facefusion.uis.components import about, age_modifier_options, background_remover_options, deep_swapper_options, download, execution, execution_thread_count, expression_restorer_options, face_debugger_options, face_detector, face_editor_options, face_enhancer_options, face_landmarker, face_masker, face_selector, face_swapper_options, face_tracker, frame_colorizer_options, frame_enhancer_options, instant_runner, job_manager, job_runner, lip_syncer_options, memory, output, output_options, panel_layout, preview, preview_options, processors, shell_nav, source, target, temp_frame, terminal, trim_frame, tutorial, ui_workflow, voice_extractor, workflow, workspace_tabs


def pre_check() -> bool:
	return True


def render() -> gradio.Blocks:
	current_view = shell_nav.prepare_launch_view()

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
	current_tab = workspace_tabs.reset_tab()

	with gradio.Row(elem_classes = [ 'shell-workspace-grid' ], equal_height = False):
		with gradio.Column(scale = 4, min_width = 360, elem_id = 'shell-pane-inspector', elem_classes = [ 'shell-pane', 'shell-pane-inspector' ]):
			workspace_tabs.render(current_tab)
			tab_panels = []

			with gradio.Column(elem_id = 'ff-inspector-body', elem_classes = [ 'ff-inspector-body' ]):
				with gradio.Column(visible = True, elem_id = 'ws-tab-panel-media', elem_classes = workspace_tabs.tab_panel_classes('media', current_tab == 'media')) as media_tab:
					with panel_layout.section('source'):
						source.render()
					with panel_layout.section('target'):
						target.render()
					with panel_layout.section('output'):
						output.render()
					tutorial.render()
					with gradio.Accordion(label = translator.get('uis.shell_terminal_accordion'), open = False, elem_classes = [ 'ff-sub-accordion' ]):
						terminal.render()
				tab_panels.append(media_tab)

				with gradio.Column(visible = True, elem_id = 'ws-tab-panel-process', elem_classes = workspace_tabs.tab_panel_classes('process', current_tab == 'process')) as process_tab:
					with panel_layout.section('processors', default_open = True):
						processors.render()
					with panel_layout.section('face_swapper', follows_processors = True):
						face_swapper_options.render()
					with panel_layout.section('face_enhancer', follows_processors = True):
						face_enhancer_options.render()
					with panel_layout.section('frame_enhancer', follows_processors = True):
						frame_enhancer_options.render()
					with panel_layout.section('expression_restorer', follows_processors = True):
						expression_restorer_options.render()
					with panel_layout.section('age_modifier', follows_processors = True):
						age_modifier_options.render()
					with panel_layout.section('background_remover', follows_processors = True):
						background_remover_options.render()
					with panel_layout.section('deep_swapper', follows_processors = True):
						deep_swapper_options.render()
					with panel_layout.section('face_editor', follows_processors = True):
						face_editor_options.render()
					with panel_layout.section('frame_colorizer', follows_processors = True):
						frame_colorizer_options.render()
					with panel_layout.section('lip_syncer', follows_processors = True):
						lip_syncer_options.render()
					with panel_layout.section('voice_extractor', follows_processors = True):
						voice_extractor.render()
					with panel_layout.section('face_debugger', follows_processors = True):
						face_debugger_options.render()
				tab_panels.append(process_tab)

				with gradio.Column(visible = True, elem_id = 'ws-tab-panel-face', elem_classes = workspace_tabs.tab_panel_classes('face', current_tab == 'face')) as face_tab:
					with panel_layout.section('face_selector', default_open = True):
						face_selector.render()
					with panel_layout.section('face_masker', default_open = False):
						face_masker.render()
				tab_panels.append(face_tab)

			workspace_tabs.register_panels(tab_panels)

		with gradio.Column(scale = 7, min_width = 420, elem_id = 'shell-pane-preview', elem_classes = [ 'shell-pane', 'shell-pane-preview' ]):
			with gradio.Column(elem_id = 'ff-preview-runbar', elem_classes = [ 'ff-preview-runbar' ]):
				with gradio.Row(elem_classes = [ 'ff-runbar-top' ]):
					ui_workflow.render()
					instant_runner.render()
				with gradio.Column(elem_id = 'ff-runbar-drawer', elem_classes = [ 'ff-runbar-drawer' ]):
					job_runner.render()
					job_manager.render()
			preview.render()
			preview_options.render()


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
			with panel_layout.section('workflow'):
				workflow.render()
			with panel_layout.section('execution'):
				execution.render()
			with panel_layout.section('execution_thread_count'):
				execution_thread_count.render()
			with panel_layout.section('memory'):
				memory.render()
			with panel_layout.section('temp_frame'):
				temp_frame.render()
			with panel_layout.section('output_options'):
				output_options.render()
		with gradio.Column(scale = 5, elem_classes = [ 'shell-pane' ]):
			gradio.Markdown(
				value = '**' + translator.get('uis.shell_pane_face') + '**',
				elem_classes = [ 'shell-pane-title' ]
			)
			with panel_layout.section('trim_frame'):
				trim_frame.render()
			with panel_layout.section('face_tracker'):
				face_tracker.render()
			with panel_layout.section('face_detector'):
				face_detector.render()
			with panel_layout.section('face_landmarker'):
				face_landmarker.render()


def render_about() -> None:
	with gradio.Column(elem_classes = [ 'shell-pane', 'shell-pane-narrow' ]):
		with panel_layout.section('about_page', default_open = True):
			about.render_page()


def listen() -> None:
	about.listen()
	shell_nav.listen()
	workspace_tabs.listen()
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
	preview_options.listen()
	trim_frame.listen()
	face_selector.listen()
	face_tracker.listen()
	face_masker.listen()
	face_detector.listen()
	face_landmarker.listen()
	voice_extractor.listen()
	workflow.listen()
	preview.listen()
	panel_layout.listen()


def run(ui : gradio.Blocks) -> None:
	from os.path import dirname

	from facefusion.ai_control.docs import canonical_markdown_path

	ui.launch(
		favicon_path = 'facefusion.ico',
		inbrowser = state_manager.get_item('open_browser'),
		allowed_paths = [ dirname(canonical_markdown_path()) ]
	)
