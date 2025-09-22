from loopOPENDART import loopOPENDART

key='04a47a5a8db8845813a5a8eb45d45e72aeed15ab'
testloop=loopOPENDART(key)
testloop._doQuery('delete from filing_updates','w')
testloop.outside_filings()