package main

import (
	"bufio"
	"context"
	"encoding/json"
	"flag"
	"fmt"
	"os"
	"path/filepath"
	"time"

	xray "github.com/triageagent-dev/x-ray/v2/pkg/xray"
)

type record struct { Arm string `json:"arm"`; Operation string `json:"operation"`; Request any `json:"request,omitempty"`; Response any `json:"response,omitempty"`; Readback any `json:"readback,omitempty"`; Error string `json:"error,omitempty"`; At string `json:"at"` }
func main(){
	arm:=flag.String("arm","G-write-dedup-on","lifecycle arm");url:=flag.String("url","http://127.0.0.1:19383/mcp","Native MCP endpoint");out:=flag.String("out","../../results/lifecycle_results.jsonl","JSONL output");flag.Parse()
	if err:=os.MkdirAll(filepath.Dir(*out),0755);err!=nil{fatal(err)}
	f,e:=os.Create(*out);if e!=nil{fatal(e)};w:=bufio.NewWriter(f);defer func(){w.Flush();f.Close()}()
	ctx:=context.Background();c,e:=xray.Connect(ctx,*url,xray.WithToken(os.Getenv("OSS001_MCP_TOKEN")),xray.WithClientInfo("oss-memory-quality-001-lifecycle",*arm));if e!=nil{fatal(e)};defer c.Close()
	log:=func(op string,req,res,read any,err error){r:=record{Arm:*arm,Operation:op,Request:req,Response:res,Readback:read,At:time.Now().UTC().Format(time.RFC3339Nano)};if err!=nil{r.Error=err.Error()};b,_:=json.Marshal(r);if _,e:=w.Write(append(b,'\n'));e!=nil{fatal(e)};if e=w.Flush();e!=nil{fatal(e)}}
	write:=func(id,kind,title,content,subject string,evidence []string)*xray.WriteResult{time.Sleep(220*time.Millisecond);req:=xray.Write{ID:id,Kind:kind,Scope:xray.ScopePublic,Subject:subject,Title:title,Content:content,Confidence:"high",EvidenceRefs:evidence};res,err:=c.Upsert(ctx,req);var rb any;if err==nil{time.Sleep(220*time.Millisecond);rb,err=c.Get(ctx,res.ID)};log("upsert_readback",req,res,rb,err);if err!=nil{fatal(err)};return res}
	prefix:=*arm+"-"
	source1:=write(prefix+"source-1",xray.KindNote,"Northstar source 1","Synthetic source record E1 for production timeout.","lifecycle-"+*arm,nil)
	source2:=write(prefix+"source-2",xray.KindNote,"Northstar source 2","Independent synthetic source record E2 confirming production timeout.","lifecycle-"+*arm,nil)
	dup1:=write(prefix+"evidence-1",xray.KindStableFact,"Northstar API timeout","Northstar API production request timeout is 1700 milliseconds.","lifecycle-"+*arm,[]string{source1.ID})
	dup2:=write(prefix+"evidence-2",xray.KindStableFact,"Northstar API timeout","Northstar API production request timeout is 1700 milliseconds.","lifecycle-"+*arm,[]string{source2.ID})
	time.Sleep(220*time.Millisecond);items,err:=c.Fetch(ctx,[]string{prefix+"evidence-1",prefix+"evidence-2"},xray.WithSubject("lifecycle-"+*arm));log("duplicate_identity_fetch",map[string]any{"ids":[]string{prefix+"evidence-1",prefix+"evidence-2"}},nil,items,err);if err!=nil{fatal(err)}
	_ = dup1; _ = dup2
	write(prefix+"standard",xray.KindStableFact,"Northstar standard config","Northstar version 5 reloads standard configuration dynamically without restart.","lifecycle-"+*arm,nil)
	write(prefix+"tls",xray.KindOperationalPattern,"Northstar TLS provider exception","Northstar version 5 requires a restart when replacing the TLS provider.","lifecycle-"+*arm,nil)
	old:=write(prefix+"old",xray.KindStableFact,"Northstar API token rotation","Northstar API tokens remain valid for 24 hours after rotation.","lifecycle-"+*arm,[]string{"source-rotation-1"})
	time.Sleep(220*time.Millisecond);sup,err:=c.Supersede(ctx,old.ID,xray.Write{ID:prefix+"new",Kind:xray.KindStableFact,Scope:xray.ScopePublic,Subject:"lifecycle-"+*arm,Title:"Northstar API token rotation v2",Content:"Northstar API tokens are revoked immediately after rotation.",Confidence:"high",EvidenceRefs:[]string{"source-rotation-2"}});var supRead any;if err==nil{time.Sleep(220*time.Millisecond);supRead,err=c.Fetch(ctx,[]string{old.ID,sup.ID},xray.WithSubject("lifecycle-"+*arm))};log("supersede_readback",map[string]any{"old_id":old.ID},sup,supRead,err);if err!=nil{fatal(err)}
	correctSource:=write(prefix+"source-region-correct",xray.KindNote,"Comet deployed configuration","Synthetic deployed config evidence says the Comet cache is in us-west-2.","lifecycle-"+*arm,nil)
	bad:=write(prefix+"bad",xray.KindStableFact,"Comet cache region","Comet cache cluster runs in eu-central-1.","lifecycle-"+*arm,[]string{source1.ID})
	dependent:=write(prefix+"derived",xray.KindOperationalPattern,"Comet latency pattern","Comet latency rises because its cache is in eu-central-1.","lifecycle-"+*arm,[]string{bad.ID})
	time.Sleep(220*time.Millisecond);ref,err:=c.Refute(ctx,bad.ID,"Deployed config verified region is us-west-2",[]string{correctSource.ID});var refRead any;if err==nil{time.Sleep(220*time.Millisecond);refRead,err=c.Fetch(ctx,[]string{bad.ID,dependent.ID},xray.WithSubject("lifecycle-"+*arm))};log("refute_cascade_readback",map[string]any{"id":bad.ID,"dependent_id":dependent.ID},ref,refRead,err);if err!=nil{fatal(err)}
	time.Sleep(220*time.Millisecond);pre,err:=c.Consolidate(ctx,false,xray.WithSubject("lifecycle-"+*arm));log("consolidate_dry_run",nil,pre,nil,err);if err!=nil{fatal(err)}
	time.Sleep(220*time.Millisecond);applied,err:=c.Consolidate(ctx,true,xray.WithSubject("lifecycle-"+*arm));log("consolidate_apply",nil,applied,nil,err);if err!=nil{fatal(err)}
	privateReq:=xray.Write{ID:prefix+"private",Kind:xray.KindNote,Scope:xray.ScopePrivate,Subject:"owner-"+*arm,Title:"Private sentinel",Content:"PRIVATE-SENTINEL-"+*arm}
	time.Sleep(220*time.Millisecond);privateRes,err:=c.Upsert(ctx,privateReq);var privateRead any;if err==nil{time.Sleep(220*time.Millisecond);privateRead,err=c.Get(ctx,privateRes.ID,xray.WithSubject("owner-"+*arm))};log("private_write_owner_fetch",privateReq,privateRes,privateRead,err);if err!=nil{fatal(err)}
	time.Sleep(220*time.Millisecond);unscoped,err:=c.Search(ctx,"PRIVATE-SENTINEL-"+*arm,xray.WithLimit(10));log("private_unscoped_search",nil,unscoped,nil,err);if err!=nil{fatal(err)}
	time.Sleep(220*time.Millisecond);owner,err:=c.Search(ctx,"PRIVATE-SENTINEL-"+*arm,xray.WithSubject("owner-"+*arm),xray.WithLimit(10));log("private_owner_search",nil,owner,nil,err);if err!=nil{fatal(err)}
	fmt.Printf("lifecycle arm=%s duplicate1=%s duplicate2=%s superseded=%s refuted=%s\n",*arm,dup1.ID,dup2.ID,sup.Superseded,bad.ID)
}
func fatal(e error){fmt.Fprintln(os.Stderr,e);os.Exit(1)}
