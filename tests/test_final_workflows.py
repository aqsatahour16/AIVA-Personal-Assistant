from datetime import date, timedelta
import pytest
import auth, memory, config, hitl
from conversation import AIVAConversation
from tools import get_schedule
from agent import run_agent
from calendar_input import parse_date

@pytest.fixture
def accounts(monkeypatch):
    monkeypatch.setattr(memory,'STATE_DIR',config.STATE_DIR)
    monkeypatch.setattr(auth,'AUTH_DIR',config.STATE_DIR/'auth')
    monkeypatch.setattr(auth,'AUTH_DB',config.STATE_DIR/'auth'/'auth.db')
    auth.initialize_owner('FictionalOwner!12345')
    owner=auth.login('owner','FictionalOwner!12345')['session_token']
    auth.create_professor_access(owner,'FictionalFaculty!12345')
    professor=auth.login('professor','FictionalFaculty!12345')['session_token']
    return {'personal':owner,'professor':professor}

def titles(day,mode):
    return [e['title'] for e in get_schedule(day,mode)['events']]

@pytest.mark.parametrize('mode',['personal','professor'])
def test_calendar_lifecycle(accounts,mode):
    token=accounts[mode]; c=AIVAConversation(mode); other='personal' if mode=='professor' else 'professor'
    day='2030-12-03'
    r=c.chat('Can you please add Introduction to AI Exam on December 3rd, 2030 at 1 p.m. in my schedule?',token)
    assert r['stop_reason']=='clarification_required',r
    r=c.chat('Until 3 p.m.',token)
    assert r['stop_reason']=='approval_pending',r
    assert 'Introduction to AI Exam' not in titles(day,mode)
    r=c.chat('Yes, that is correct.',token)
    assert r['stop_reason']=='executed',r
    assert 'Introduction to AI Exam' in titles(day,mode)
    assert 'Introduction to AI Exam' not in titles(day,other)
    r=c.chat('Add shopping on December 3, 2030 from 1 PM to 4 PM.',token)
    assert r['stop_reason']=='schedule_conflict',r
    r=c.chat('You can do it from 4 PM to 6 PM.',token)
    assert r['stop_reason']=='approval_pending',r
    assert c.chat('yes',token)['stop_reason']=='executed'
    r=c.chat('Move shopping on December 3, 2030 to 8 PM to 10 PM.',token)
    assert r['stop_reason']=='approval_pending',r
    assert c.chat('yes',token)['stop_reason']=='executed'
    assert next(e for e in get_schedule(day,mode)['events'] if e['title']=='shopping')['start']=='20:00'
    r=c.chat('Remove shopping on December 3, 2030.',token)
    assert r['stop_reason']=='approval_pending',r
    assert 'shopping' in titles(day,mode)
    assert c.chat('yes',token)['stop_reason']=='executed'
    assert 'shopping' not in titles(day,mode)

@pytest.mark.parametrize('mode',['personal','professor'])
def test_memory_confirmation(accounts,mode):
    c=AIVAConversation(mode); token=accounts[mode]
    assert c.chat('Remember that I prefer studying in the evening.',token)['stop_reason']=='memory_approval_pending'
    assert not memory.get_memories(mode)
    assert c.chat('yes',token)['stop_reason']=='memory_saved'
    assert 'evening' in c.chat('What do you remember about me?',token)['answer']
    assert not memory.get_memories('personal' if mode=='professor' else 'professor')

def test_date_and_fitness():
    assert date.today().strftime('%B %d, %Y') in run_agent("What is today's date?",mode='professor')['answer']
    assert parse_date('tomorrow')==(date.today()+timedelta(days=1)).isoformat()
    r=run_agent('What is my fitness plan for today?',mode='professor')
    assert r['stop_reason']=='answer' and r['usage']['total_tokens']==0

def test_demo_write_blocked():
    r=run_agent('Add shopping tomorrow from 4 PM to 6 PM.',mode='demo')
    assert r['stop_reason']=='access_denied' and not r['pending_requests']

@pytest.mark.parametrize('mode',['personal','professor'])
def test_denial_and_wrong_account(accounts,mode):
    token=accounts[mode]; other=accounts['personal' if mode=='professor' else 'professor']
    c=AIVAConversation(mode); day='2030-12-04'
    assert c.chat('Add shopping on December 4, 2030 from 4 PM to 6 PM.',token)['stop_reason']=='approval_pending'
    assert c.chat('no',token)['stop_reason']=='denied'
    assert 'shopping' not in titles(day,mode)
    assert c.chat('Add shopping on December 4, 2030 from 4 PM to 6 PM.',token)['stop_reason']=='approval_pending'
    assert c.chat('yes',other)['stop_reason']=='not available'
    assert 'shopping' not in titles(day,mode)

@pytest.mark.parametrize('mode',['personal','professor'])
def test_expense_and_task_execution(accounts,mode):
    from data_loader import load_data
    c=AIVAConversation(mode); token=accounts[mode]
    def grocery():
        return next(e['amount'] for e in load_data('finances',mode)['expenses'] if e['category']=='Groceries')
    assert c.chat('Update my groceries budget to $250.',token)['stop_reason']=='approval_pending'
    assert grocery()==220
    assert c.chat('yes',token)['stop_reason']=='executed'
    assert grocery()==250
    assert c.chat('Mark Organize wardrobe as done.',token)['stop_reason']=='approval_pending'
    assert c.chat('yes',token)['stop_reason']=='executed'
    assert next(t for t in load_data('tasks',mode)['tasks'] if t['id']=='TASK005')['status']=='completed'
