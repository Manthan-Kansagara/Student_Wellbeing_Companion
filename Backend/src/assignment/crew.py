import os

from crewai import Agent, Crew, LLM, Process, Task
from crewai.project import CrewBase, agent, crew, task


def configured_llm() -> LLM:
    """Use the Groq model configured for this project instead of CrewAI's default."""
    return LLM(
        # Groq's hosted model ID is openai/gpt-oss-20b; the leading groq/
        # tells LiteLLM to route the request to Groq rather than OpenAI.
        model=os.getenv("MODEL", "groq/openai/gpt-oss-20b"),
        api_key=os.getenv("GROQ_API_KEY"),
    )

@CrewBase
class Assignment():
    """CrewAI flow for the Student Wellbeing Companion."""

    agents_config = 'config/agents.yaml'
    tasks_config = 'config/tasks.yaml'

    @agent
    def wellbeing_guide(self) -> Agent:
        return Agent(
            config=self.agents_config['wellbeing_guide'],
            llm=configured_llm(),
            verbose=True
        )

    @task
    def assess_and_respond(self) -> Task:
        return Task(
            config=self.tasks_config['assess_and_respond'],
            agent=self.wellbeing_guide(),
            function=self._collaborative_response
        )

    def _collaborative_response(self, context: str, student_issue: str) -> str:
        # Use one direct response so everyday conversation is not forced through
        # multiple mental-health specialist replies or advice templates.
        response_task = Task(
            description=(
                "Respond to the user's latest message in the context provided. "
                "This assistant only answers questions about student mental health, "
                "emotional wellbeing, stress, coping, and related support. For a "
                "request outside that scope, do not answer its substance; briefly "
                "explain the scope and invite an in-scope question. Greetings, "
                "thanks, and acknowledgements are welcome and should get a brief, "
                "natural reply. When the user raises a wellbeing concern, respond "
                "supportively and do not diagnose. "
                f"Latest user message: {student_issue}"
            ),
            expected_output="A concise, natural reply that fits the user's latest message.",
        )
        return self.wellbeing_guide().execute_task(task=response_task, context=context)

    @crew
    def crew(self) -> Crew:
        """Create the student wellbeing response crew."""
        return Crew(
            agents=self.agents,
            tasks=[self.assess_and_respond()],
            process=Process.sequential,
            verbose=False
        )
