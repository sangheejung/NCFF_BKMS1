from loopOPENDART import loopOPENDART
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.combining import OrTrigger
from apscheduler.triggers.cron import CronTrigger

key='04a47a5a8db8845813a5a8eb45d45e72aeed15ab'
sched = BlockingScheduler(timezone='Asia/Seoul')
intra_trigger = OrTrigger([
   CronTrigger(hour=9, minute='1-59'),
   CronTrigger(hour='10-14', minute='*'),
   CronTrigger(hour=15, minute='0-29')
])

def loop(obj):
    obj.setToday()
    obj.clear_updates()
    if obj.checkHoliday():
        if sched.get_job('outside'):
            sched.remove_job('outside')
        if sched.get_job('intra'):
            sched.remove_job('intra')
        if sched.get_job('close'):
            sched.remove_job('close')
        return None
    else:
        sched.add_job(obj.outside_filings,'cron', hour=9, id='outside',replace_existing=True)
        sched.add_job(obj.intra_update, intra_trigger, id='intra', replace_existing=True)
        sched.add_job(obj.close, 'cron', hour=15,minute=30, id='close', replace_existing=True)
        return None

loopobj=loopOPENDART(key)
loop(loopobj)

sched.add_job(loop, 'cron',day_of_week='0-4',hour=8,id='loop', replace_existing=True, args=[loopobj])
sched.start()