// Run in the same synthetic host as lifecycle.py, through registered commands.
// Check settings in memory and in the persistence adapter, not phase variables.
{
    enum { Open=0, Style=3, Color=4, Accept=5, Blur=6, Gap=9, FocusColor=13,
           FocusStyle=12, FocusGap=16, Show=17, Hide=18, Request=19, Dialog=20, Cancel=21, Yes=22 };
    const int chosen=pack((Settings){150,90,1,2,1,1,4});
    const int defaults=pack(stock_settings());
    const int cyan=pack((Settings){150,90,1,3,1,1,4});
    const int restarted=pack((Settings){100,100,0,3,0,1,2});
    for(int scene=0;scene<12;scene++){
        sz=&size;
        bind_display();
        values=saved=chosen;
        acts[Show](&e);
        acts[Open](&e);
        acts[FocusColor](&e);
        int before=changes;
        if(scene!=10)acts[Request](&e);
        if(scene!=9 && scene!=11)acts[Dialog](&e);
        switch(scene){
        case 0: acts[Hide](&e); break;
        case 1: acts[Hide](&e); acts[Show](&e); acts[Open](&e); break;
        case 2: sz=&newSize; bind_display(); break;
        case 3: acts[Cancel](&e); break;
        case 4: acts[Show](&e); break;
        case 5: acts[Open](&e); break;
        case 6: op=NULL; bind_display(); op=&opacity; bind_display(); break;
        case 7: visible=NULL; bind_display(); visible=e.registeredLayer; bind_display(); break;
        case 8: visible=NULL; acts[Yes](&e);acts[Accept](&e); visible=e.registeredLayer; break;
        case 9: acts[Cancel](&e); acts[Dialog](&e); break;
        case 10: break; // Dialog activation without a Restore request.
        case 11: break; // Request without a dialog.
        }
        acts[Yes](&e);acts[Accept](&e);
        acts[Cancel](&e);
        color.v=4;acts[Color](&e);acts[Blur](&e);
        assert(values==chosen && saved==chosen && before==changes);
        acts[Hide](&e);
        bind_display();
        acts[FocusGap](&e);gap.v=.9f;acts[Gap](&e);acts[Blur](&e);
        assert(values==chosen && saved==chosen && before==changes);
    }

    // A tab preview can have all seven widgets and still own no input.
    acts[Show](&e);bind_display();acts[FocusGap](&e);
    gap.v=.9f;acts[Gap](&e);acts[Blur](&e);
    assert(values==chosen && saved==chosen);
    // Closing while construction is pending must also defeat the later poll.
    op=NULL;bind_display();acts[Open](&e);acts[Hide](&e);
    op=&opacity;bind_display();acts[FocusColor](&e);
    color.v=4;acts[Color](&e);acts[Blur](&e);
    assert(values==chosen && saved==chosen);
    // First construction delayed until focus.
    sz=&size;op=NULL;bind_display();acts[Show](&e);
    acts[FocusGap](&e);acts[Open](&e);op=&opacity;
    acts[FocusColor](&e);color.v=3;acts[Color](&e);acts[Blur](&e);
    assert(values==cyan && saved==cyan);

    // The real prompt can blur its source. No change or focus during it,
    // then a single confirmation and a queued Color from the former row.
    acts[FocusColor](&e);acts[Request](&e);acts[Blur](&e);acts[Dialog](&e);
    acts[FocusGap](&e);gap.v=.9f;acts[Gap](&e);
    assert(values==cyan && saved==cyan);
    int before=changes;
    acts[Yes](&e);acts[Accept](&e);acts[Cancel](&e);
    color.v=4;acts[Color](&e);acts[Blur](&e);
    assert(values==defaults && saved==defaults && changes==before+1);
    acts[FocusColor](&e);color.v=3;acts[Color](&e);acts[Blur](&e);
    acts[Accept](&e);
    assert(values==restarted && saved==restarted && changes==before+2);
    assert(sub.v==.75f && brightness.v==.3f);
    puts("PASS 12 stale dialog paths, hidden edits, queued Color, late construction, one-shot Reset and fresh focus");

    // Inject Close from each setter, and just after all seven as a control.
    // Polling can repair the widgets but cannot restore input authority.
    for(int opening=0;opening<2;opening++)for(int reset=0;reset<2;reset++)
    for(int at=0;at<=7;at++){
        values=saved=chosen;
        acts[Show](&e);
        if(!opening)acts[Open](&e);
        int start=sets,prior=changes;
        close_at=start+at;
        if(at)close_event=&e;
        acts[opening?Open:FocusColor](&e);
        if(!at)acts[Hide](&e);
        assert(!close_event && sets==start+(at?at:7));
        if(opening)acts[FocusColor](&e);
        if(reset){
            acts[Request](&e);acts[Dialog](&e);acts[Yes](&e);acts[Accept](&e);
        }else{
            color.v=4;acts[Color](&e);acts[Blur](&e);
        }
        bind_display();acts[FocusGap](&e);gap.v=.9f;acts[Gap](&e);acts[Blur](&e);
        assert(values==chosen && saved==chosen && changes==prior);
        acts[Open](&e);acts[FocusColor](&e);color.v=3;acts[Color](&e);acts[Blur](&e);
        assert(values==cyan && saved==cyan && changes==prior+1);
    }
    // A Close from a different layer must not abort a legitimate update.
    DisplayEvent foreign={.registeredLayer=visible==layers?layers+1:layers};
    close_at=sets+2;close_event=&foreign;acts[FocusColor](&e);
    color.v=2;acts[Color](&e);acts[Blur](&e);
    assert(!close_event && values==chosen && saved==chosen);

    // Never commit a partial Reset, interrupted Style dependency update
    // or a value returned after the widget's list was closed.
    for(int scene=0;scene<3;scene++){
        acts[Open](&e);acts[scene==1?FocusStyle:FocusColor](&e);
        int prior=changes;
        close_at=scene==0?sets+4:scene==1?sets+1:-1;
        close_event=&e;
        if(scene==0){acts[Request](&e);acts[Dialog](&e);acts[Yes](&e);acts[Accept](&e);}
        if(scene==1){style.v=0;acts[Style](&e);}
        if(scene==2){color.v=4;acts[Color](&e);}
        acts[Blur](&e);bind_display();
        assert(!close_event && values==chosen && saved==chosen && changes==prior);
        // Hidden values are immaterial. A real reopen must repaint all three.
        acts[Open](&e);
        assert(color.v==2 && style.v==1 && width.v==2);
    }
    puts("PASS 28 nested Close paths, 4 post-sync controls, fresh reopen, foreign Close and interrupted Reset, Style and Color");

    // Close inside the layer or any of the twenty control lookups.
    // Dialog activation checks the owner twice. Open also checks it twice.
    for(int path=0;path<5;path++){
        int count=path==0 || path==2 ? 21 : 22;
        for(int at=1;at<=count;at++){
            values=saved=chosen;
            acts[Open](&e);acts[FocusColor](&e);
            if(path==1 || path==2)acts[Request](&e);
            if(path==2)acts[Dialog](&e);
            if(path==4)acts[Hide](&e);
            int prior=changes;
            close_at=0;close_lookup=at;close_event=&e;
            if(path==0)acts[Request](&e);
            if(path<2)acts[Dialog](&e);
            if(path<3){acts[Yes](&e);acts[Accept](&e);}
            else acts[Open](&e);
            assert(!close_lookup && !close_event);
            bind_display();acts[FocusColor](&e);color.v=4;acts[Color](&e);acts[Blur](&e);
            assert(values==chosen && saved==chosen && prior==changes);
        }
    }
    puts("PASS 64 interrupted Reset lookups and 44 interrupted opens");

    // A modal can cancel while the outer command is resolving widgets.
    // No stale confirmation may survive. A fresh focus must still work.
    interrupt_action=Cancel;
    for(int path=0;path<3;path++)for(int at=1;at<=(path==1?22:21);at++){
        values=saved=chosen;
        acts[Open](&e);acts[FocusColor](&e);
        if(path>0)acts[Request](&e);
        if(path==2)acts[Dialog](&e);
        int prior=changes;
        close_at=0;close_lookup=at;close_event=&e;
        if(path==0)acts[Request](&e);
        if(path<2)acts[Dialog](&e);
        acts[Yes](&e);acts[Accept](&e);acts[Accept](&e);
        assert(!close_event && !close_lookup && prior==changes && values==chosen && saved==chosen);
        acts[FocusColor](&e);color.v=3;acts[Color](&e);acts[Blur](&e);
        assert(values==cyan && saved==cyan && changes==prior+1);
    }

    // The reverse order: an acceptance delivered inside Cancel.
    values=saved=chosen;
    acts[Open](&e);acts[FocusColor](&e);acts[Request](&e);acts[Dialog](&e);
    int prior=changes;
    acts[Yes](&e);
    interrupt_action=Accept;close_at=0;close_lookup=1;close_event=&e;
    acts[Cancel](&e);acts[Accept](&e);
    assert(!close_event && !close_lookup && prior==changes && values==chosen && saved==chosen);
    // If a second Restore completes during the first lookup, the
    // interrupted outer command must not paint all seven rows again.
    for(int at=1;at<=21;at++){
        values=saved=chosen;
        acts[Open](&e);acts[FocusColor](&e);acts[Request](&e);acts[Dialog](&e);acts[Yes](&e);
        int paints=sets;
        prior=changes;close_lookup=at;close_event=&e;
        acts[Accept](&e);
        assert(!close_event && !close_lookup && changes==prior+1 && sets==paints+7);
        assert(values==defaults && saved==defaults);
    }
    interrupt_action=Hide;
    puts("PASS 21 nested duplicate Restores, one repaint and one update each");

    // A canceled. B opens on the same registered layer and a stale
    // Restore arrives before the player decides what to do with B.
    for(int accept=0;accept<2;accept++){
        values=saved=chosen;
        acts[Open](&e);acts[FocusColor](&e);acts[Request](&e);acts[Dialog](&e);
        acts[Cancel](&e);acts[FocusColor](&e);acts[Request](&e);acts[Dialog](&e);
        prior=changes;
        acts[Accept](&e);acts[Yes](&foreign);acts[Accept](&e);
        assert(values==chosen && saved==chosen && changes==prior);
        if(accept){acts[Yes](&e);acts[Accept](&e);}
        acts[Cancel](&e);acts[Accept](&e);
        assert(values==(accept?defaults:chosen) && saved==values && changes==prior+accept);
    }
    puts("PASS delayed orphan Restore ignored in fresh dialog, foreign Yes, real Yes and No");
    puts("PASS 64 nested cancellations, reverse acceptance inside Cancel and fresh editing");

    // Native Pause returned to the same highlighted Color row after Cancel
    // without a new Focused. Replay the first Left, then close to persist.
    enum { ReturnRow=23 };
    const int pink=pack((Settings){50,100,1,4,0,1,10});
    const int left=pack((Settings){50,100,1,3,0,1,10});
    values=saved=pink;
    acts[Open](&e);acts[FocusColor](&e);acts[Request](&e);acts[Dialog](&e);
    acts[Cancel](&e);acts[Cancel](&e);acts[Cancel](&e);acts[ReturnRow](&e);
    color.v=3;acts[Color](&e);acts[Hide](&e);
    assert(values==left && saved==left && color.v==3);

    // The native transition tail, not Cancel or Yes, hands the row back.
    // Exercise every first command, including locked Classic rows on Dot.
    const float cancelEdit[]={0,3,.55f,.95f,0,3,.5f};
    const float resetEdit[]={1,1,.30f,.95f,0,3,.5f};
    for(int yes=0;yes<2;yes++)for(int i=0;i<7;i++){
        values=saved=chosen;
        acts[Open](&e);acts[focus[i]](&e);acts[Request](&e);acts[Dialog](&e);
        int oldSets=sets;
        if(yes){acts[Yes](&e);acts[Accept](&e);}
        acts[Cancel](&e);acts[Cancel](&e);acts[ReturnRow](&e);
        assert(sets==oldSets+7*yes && values==(yes?defaults:chosen));
        int old=changes;
        // A late notification of the value just painted must be inert.
        acts[actions[i]](&e);
        assert(changes==old && saved==values);
        controls[i]->v=yes?resetEdit[i]:cancelEdit[i];
        acts[actions[i]](&e);acts[Blur](&e);
        Settings expected=yes?stock_settings():unpack(chosen);
        switch(i){
        case 0:expected.style=yes;break;
        case 1:expected.color=yes?1:3;break;
        case 2:expected.size=yes?110:160;break;
        case 3:expected.opacity=95;break;
        case 4:expected.outline=0;break;
        case 5:if(!yes)expected.thickness=2;break;
        case 6:if(!yes)expected.gap=5;break;
        }
        assert(values==pack(expected) && saved==values);
        assert(changes==old+(!yes || i<5));
        if(yes && i>=5)assert(width.v==4 && gap.v==.2f);
    }
    puts("PASS first Left on Pink after Cancel, first input on all seven rows after both answers");

    // No returning without the original source, owner and uninterrupted controls.
    for(int yes=0;yes<2;yes++)for(int path=0;path<14;path++){
        sz=&size;values=saved=chosen;
        acts[Open](&e);acts[FocusColor](&e);acts[Request](&e);acts[Dialog](&e);
        if(path==0)acts[Blur](&e);
        if(path==1)acts[FocusGap](&e);
        if(path==2){gap.v=.9f;acts[Gap](&e);}
        if(yes){acts[Yes](&e);acts[Accept](&e);}
        acts[Cancel](&e);
        int old=changes;
        switch(path){
        case 3:acts[Hide](&e);break;
        case 4:acts[Open](&e);break;
        case 5:acts[Show](&e);break;
        case 6:sz=&newSize;break;
        case 7:visible=NULL;bind_display();visible=e.registeredLayer;bind_display();break;
        case 8:color.v=4;break; // Widget changed without a command.
        case 9:color.v=4;acts[Color](&e);break; // Queued setter before return.
        case 10:acts[Blur](&e);break;
        case 11:acts[FocusGap](&e);break;
        case 12:acts[ReturnRow](&foreign);break;
        case 13:acts[ReturnRow](&e);acts[Blur](&e);break;
        }
        if(path!=12)acts[ReturnRow](&e);
        color.v=3;acts[Color](&e);acts[Blur](&e);
        assert(values==(yes?defaults:chosen) && saved==values && changes==old);
        acts[Hide](&e);
    }
    // Close, blur or a new focus during a return lookup or its widget read.
    for(int which=0;which<3;which++)for(int at=0;at<=21;at++){
        sz=&size;values=saved=chosen;
        acts[Open](&e);acts[FocusColor](&e);acts[Request](&e);acts[Dialog](&e);acts[Cancel](&e);
        int old=changes;
        interrupt_action=which==0?Hide:which==1?Blur:FocusGap;
        close_at=at?0:-1;close_lookup=at;close_event=&e;
        acts[ReturnRow](&e);
        assert(!close_event && !close_lookup);
        color.v=3;acts[Color](&e);acts[Blur](&e);
        assert(values==chosen && saved==chosen && changes==old);
    }
    interrupt_action=Hide;
    assert(sub.v==.75f && brightness.v==.3f);
    puts("PASS 28 revoked or foreign returns and 66 interruptions across lookup and readback");

    // A blur, change, or focus delivered within Cancel's own lookup
    // must invalidate the old row before the transition tail arrives.
    for(int i=0;i<3;++i){
        values=saved=chosen;
        acts[Open](&e);acts[FocusColor](&e);acts[Request](&e);acts[Dialog](&e);
        interrupt_action=i==0?Blur:i==1?Gap:FocusGap;
        close_at=0;close_lookup=1;close_event=&e;
        acts[Cancel](&e);
        assert(!close_lookup && !close_event);
        acts[ReturnRow](&e);
        color.v=3;acts[Color](&e);acts[Blur](&e);
        assert(saved==chosen && values==chosen);
    }
    interrupt_action=Hide;

    // Repaint generates in-sync change echoes. Those are harmless, but
    // loss of row ownership must still prevent a subsequent resume.
    for(int action=0;action<2;action++)for(int at=1;at<=7;at++){
        values=saved=chosen;
        acts[Open](&e);acts[FocusColor](&e);acts[Request](&e);acts[Dialog](&e);
        interrupt_action=action?Blur:FocusGap;
        close_at=sets+at;close_event=&e;
        acts[Yes](&e);acts[Accept](&e);acts[Cancel](&e);acts[ReturnRow](&e);
        assert(!close_event && values==defaults && saved==defaults);
        color.v=3;acts[Color](&e);acts[Blur](&e);
        assert(values==defaults && saved==defaults);
    }
    interrupt_action=Hide;
    puts("PASS invalidation inside Cancel, plus blur and competing focus at each Reset setter");
}
