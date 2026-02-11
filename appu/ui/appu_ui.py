import asyncio
from typing import Optional
from prompt_toolkit import Application
from prompt_toolkit.buffer import Buffer
from prompt_toolkit.layout.containers import Window, HSplit
from prompt_toolkit.layout.controls import BufferControl, FormattedTextControl
from prompt_toolkit.layout.layout import Layout
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.keys import Keys
from prompt_toolkit.patch_stdout import patch_stdout
from prompt_toolkit.styles import Style

from appu.transport.queue_manager import QueueManager, Message

class AppuUI:
    def __init__(self, input_queue: QueueManager, message_queue: QueueManager, ui_queue: Optional[QueueManager] = None):
        """
        :param input_queue: Outgoing raw input
        :param message_queue: Outgoing responses/system events
        :param ui_queue: Incoming messages (interventions, completions)
        """
        self.input_queue = input_queue
        self.message_queue = message_queue
        self.ui_queue = ui_queue
        self.running = False
        self.consumer_task: Optional[asyncio.Task] = None
        
        # UI State
        self.input_buffer = Buffer()
        self.status_text = "appu > "
        self.status_control = FormattedTextControl(lambda: self.status_text)
        self.pending_intervention: Optional[dict] = None  # AC-2.3 State (Full Payload)
        
        # Key bindings
        self.kb = KeyBindings()
        self.setup_keybindings()

        # Layout
        self.layout = Layout(
            HSplit([
                Window(content=self.status_control, height=1, style="class:status"),
                Window(content=BufferControl(buffer=self.input_buffer)),
            ])
        )

        # Application
        self.app = Application(
            layout=self.layout,
            key_bindings=self.kb,
            full_screen=False,
            mouse_support=False,
            style=Style.from_dict({
                'status': 'bold #ansigreen',
            })
        )

    # ... (setup_keybindings omitted, it's unchanged)

    # ... (process_command omitted)
                
    # ... (KeyBindings ControlC omitted)

    # ... (run method omitted)

    # ... (handle_completion omitted)

    # ... (display_message omitted)

    # ... (handle_intervention omitted)

    async def submit_input(self, text: str):
        """
        Called when user presses Enter.
        Determines if this is a Response or a new Input.
        """
        if text.strip() == "!exit":
             await self.message_queue.put(Message(topic="system.exit", payload=None, priority=0))
             return

        if self.pending_intervention:
             # AC-2.3: Logic to resolve the pending intervention
             # Simple Validation / Transformation could go here
             # For CHOICE, mapping "1" to Option A.
             # For now, passing raw input.
             
             response_payload = {
                 "ticket_id": self.pending_intervention.get('ticket_id'),
                 "value": text
             }
             await self.message_queue.put(Message(topic="ui.response", payload=response_payload, priority=0))
             
             # Reset state
             self.pending_intervention = None
             self.status_text = "appu > "
             self.app.invalidate()
        else:
             # Standard User Input -> Dedicated Input Queue
             await self.input_queue.put(Message(topic="input.raw", payload=text, priority=1))

    def setup_keybindings(self):
        @self.kb.add(Keys.Enter)
        def _(event):
            text = self.input_buffer.text
            if text.strip():
                # Send to queue via submit_input
                self.input_buffer.reset()
                # Run as task to avoid blocking the event loop
                asyncio.create_task(self.submit_input(text))

    async def process_command(self, text: str):
        """Placeholder for command handler, to be overridden."""
        pass
                
        @self.kb.add(Keys.ControlC)
        def _(event):
            event.app.exit()

    async def run(self):
        self.running = True
        
        # Start Consumer if queue provided
        if self.ui_queue:
            self.consumer_task = asyncio.create_task(self._consumer_loop())
            
        with patch_stdout():
            # Run the prompt_toolkit application as a background task
            # Only start the UI loop. Queue processing is external now.
            try:
                await self.app.run_async()
            except asyncio.CancelledError:
                pass
            finally:
                self.running = False
                if self.consumer_task:
                    self.consumer_task.cancel()

    async def _consumer_loop(self):
        while True:
            try:
                message = await self.ui_queue.get()
                # Schedule display update. 
                # prompt_toolkit isn't thread safe, but run_async handles asyncio.
                # We need to ensure we don't block.
                await self.display_message(message)
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"[UI ERROR] {e}")

    async def handle_completion(self, text: str):
        """Renders a completion message."""
        print(f"[COMPLETED] {text}")

    async def display_message(self, message: Message):
        """
        Public API for the Router to push messages to UI.
        """
        if message.topic == "ui.intervene":
            await self.handle_intervention(message.payload)
        elif message.topic == "agent.completion":
            await self.handle_completion(message.payload)
        
        # After updating state, invalidate UI to redraw
        # handle_intervention does it, handle_completion prints (which patches stdout)
        # extra invalidate just in case?
        if self.app and self.app.is_running:
             self.app.invalidate()

    async def handle_intervention(self, payload: dict):
        """
        AC-2: Buffer Preservation logic.
        AC-2.3: State Integrity (Block and wait for response).
        Pattern-based rendering for TEXT, CHOICE, CONSENT, RATING.
        """
        self.pending_intervention = payload
        
        prompt_msg = payload.get('prompt', 'INTERVENTION')
        pattern = payload.get('pattern', 'CONSENT')
        
        if pattern == "TEXT":
             placeholder = payload.get('placeholder', 'Enter text')
             new_prompt = f"appu ({prompt_msg}) [{placeholder}] ?> "
        
        elif pattern == "CHOICE":
             options = payload.get('options', [])
             # Render as [1. OptA, 2. OptB]
             opt_str = ", ".join([f"{i+1}. {opt}" for i, opt in enumerate(options)])
             new_prompt = f"appu ({prompt_msg}) [{opt_str}] ?> "
             
        elif pattern == "RATING":
             min_v = payload.get('min_value', 1)
             max_v = payload.get('max_value', 5)
             new_prompt = f"appu ({prompt_msg}) [{min_v}-{max_v}] ?> "
             
        else: # CONSENT and others
             new_prompt = f"appu ({prompt_msg}) [y/n] ?> "

        self.status_text = new_prompt
        self.app.invalidate()

    async def submit_input(self, text: str):
        """
        Called when user presses Enter.
        Determines if this is a Response or a new Input.
        """
        if text.strip() == "!exit":
             await self.message_queue.put(Message(topic="system.exit", payload=None, priority=0))
             self.app.exit()
             return

        if self.pending_intervention:
             # AC-2.3: Logic to resolve the pending intervention
             # Simple Validation / Transformation could go here
             # For CHOICE, mapping "1" to Option A.
             # For now, passing raw input.
             
             response_payload = {
                 "ticket_id": self.pending_intervention.get('ticket_id'),
                 "value": text
             }
             await self.message_queue.put(Message(topic="ui.response", payload=response_payload, priority=0))
             
             # Reset state
             self.pending_intervention = None
             self.status_text = "appu > "
             self.app.invalidate()
        else:
             # Standard User Input -> Dedicated Input Queue
             await self.input_queue.put(Message(topic="input.raw", payload=text, priority=1))
