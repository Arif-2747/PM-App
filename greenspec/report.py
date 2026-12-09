"""Create a portable, styled GreenSpec PDF directly in memory."""
from io import BytesIO
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether, PageBreak
from datetime import date
from .engine import SOURCE, RECYCLE_SOURCE, WEIGHTS

GREEN=colors.HexColor('#164D3A'); INK=colors.HexColor('#183429'); MUTE=colors.HexColor('#53675E'); LIGHT=colors.HexColor('#EAF4EE'); LINE=colors.HexColor('#DCE8DF')

def clean(s):
    # Built-in Helvetica uses a Western encoding. Substitute unsupported characters safely.
    return escape(str(s).replace('−','-').replace('→','->').encode('cp1252',errors='replace').decode('cp1252')).replace('\n','<br/>')

def build_pdf(result, advice):
    buf=BytesIO(); p=result['product']; m=result['material']; score=result['overall']
    styles={
        'title':ParagraphStyle('title',fontName='Helvetica-Bold',fontSize=27,leading=31,textColor=INK,spaceAfter=5),
        'subtitle':ParagraphStyle('subtitle',fontName='Helvetica',fontSize=10,leading=14,textColor=MUTE,spaceAfter=12),
        'section':ParagraphStyle('section',fontName='Helvetica-Bold',fontSize=13,leading=17,textColor=GREEN,spaceBefore=12,spaceAfter=7,keepWithNext=True),
        'body':ParagraphStyle('body',fontName='Helvetica',fontSize=9.5,leading=14,textColor=INK,spaceAfter=5,wordWrap='CJK'),
        'small':ParagraphStyle('small',fontName='Helvetica',fontSize=8,leading=10,textColor=MUTE,spaceAfter=3,wordWrap='CJK'),
        'reg':ParagraphStyle('reg',fontName='Helvetica',fontSize=9,leading=12,textColor=INK,spaceAfter=3,wordWrap='CJK'),
        'cell':ParagraphStyle('cell',fontName='Helvetica',fontSize=9,leading=12,textColor=INK,wordWrap='CJK'),
        'head':ParagraphStyle('head',fontName='Helvetica-Bold',fontSize=8.5,leading=12,textColor=colors.white),
        'score':ParagraphStyle('score',fontName='Helvetica-Bold',fontSize=32,leading=36,textColor=GREEN),
    }
    P=lambda s,style='body':Paragraph(clean(s),styles[style])
    B=lambda label,value:Paragraph('<b>'+clean(label)+'</b> '+clean(value),styles['body'])
    def table(rows,widths):
        t=Table(rows,colWidths=widths,repeatRows=1,hAlign='LEFT')
        t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),GREEN),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,LIGHT]),('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),7),('LEFTPADDING',(0,0),(-1,-1),9),('RIGHTPADDING',(0,0),(-1,-1),9),('LINEBELOW',(0,0),(-1,0),.5,GREEN)]))
        return t
    story=[P('PRODUCT SCREENING REPORT','subtitle'),P(p['name'],'title'),P(f"{m['material']}  /  {p['process']}  /  {p['market']}",'subtitle')]
    score_table=Table([[P(f'{score:g}/100','score'),[P(result['band'],'section'),P(f"Reference-range sensitivity: {result['range'][0]:g}–{result['range'][1]:g} / 100. Higher is better. Not an uncertainty interval.",'small')]]],colWidths=[64*mm,110*mm]); score_table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,-1),LIGHT),('VALIGN',(0,0),(-1,-1),'MIDDLE'),('LEFTPADDING',(0,0),(-1,-1),12),('RIGHTPADDING',(0,0),(-1,-1),12),('TOPPADDING',(0,0),(-1,-1),12),('BOTTOMPADDING',(0,0),(-1,-1),12)]));story+=[score_table,Spacer(1,4*mm),B('Category:',p['category'])]
    if p.get('description'):story.append(B('Description:',p['description']))
    story += [P('01  Environmental scorecard','section')]
    rows=[[P(x,'head') for x in ['Indicator','Reference input','Score / 100','Weight']]]
    units={'Carbon':'kg carbon footprint/kg','Energy':'MJ/kg','Water':'L/kg'}
    for k,v in result['metrics'].items():
        if k=='Recyclability':reference=f"{m['recyclability_10']}/10 (ordinal judgement)"
        else:reference=f"{m[k.lower()+'_low']:g}–{m[k.lower()+'_high']:g} {units[k]}"
        rows.append([P(k,'cell'),P(reference,'cell'),P(f'{v:g}','cell'),P(f'{WEIGHTS[k]*100:g}%','cell')])
    story += [table(rows,[39*mm,75*mm,30*mm,30*mm]),Spacer(1,3*mm),P(m['notes'],'small'),P('Method: midpoints of published material-property ranges are mapped to fixed educational scoring anchors; recyclability is a judgement-based rating. The score is a per-kg material proxy, not a full product footprint. Process, use, transport, geometry and disposal are not quantified.','small'),P('02  Design recommendations','section'),P(f"Source: {advice['mode']} — {advice['note']}",'small')]
    for i,a in enumerate(advice['alternatives'],1):
        story.append(KeepTogether([B(f'{i}.',a['material']),B('Why consider it:',a['why']),B('Validate:',a['tradeoff']),Spacer(1,2*mm)]))
    story.append(B('Process improvement:',advice['process']))
    story += [PageBreak(),P('03  Regulatory screening','section'),P('Potentially relevant references only. No legal compliance determination is made. International standards are not substitutes for local law.','small')]
    for r in result['rules']:
        story.append(KeepTogether([Paragraph('<b>'+clean(f"{r['market']} · {r['relevance']}:")+'</b> '+clean(r['title']),styles['reg']),P(r['type'],'small'),P(r['summary'],'reg'),P(r['url'],'small'),Spacer(1,1*mm)]))
    story += [P('04  References & limitations','section'),P(f"M. Ashby, Material property data for engineering materials, 5th ed., Ansys Granta EduPack (2021), Table A10, p. {m['source_page']}. Educational reference values; supplier-specific data may differ.",'small'),P(SOURCE,'small'),P('US EPA, How Do I Recycle Common Recyclables? Used as qualitative guidance, not a local recycling-rate dataset.','small'),P(RECYCLE_SOURCE,'small'),P('This student prototype is not certified life-cycle assessment, a regulatory opinion or a substitute for material qualification. Validate all substitutions with engineering, safety and market-specific specialists.','small')]
    def page(canvas,doc):
        w,h=A4;canvas.setFillColor(GREEN);canvas.rect(0,h-12*mm,w,12*mm,fill=1,stroke=0);canvas.setFillColor(colors.white);canvas.setFont('Helvetica-Bold',11);canvas.drawString(18*mm,h-7.5*mm,'GREENSPEC / AI');canvas.setFont('Helvetica',8);canvas.drawRightString(w-18*mm,h-7.5*mm,'EDUCATIONAL SCREENING  •  '+date.today().isoformat());canvas.setStrokeColor(LINE);canvas.line(18*mm,13*mm,w-18*mm,13*mm);canvas.setFillColor(MUTE);canvas.setFont('Helvetica',8);canvas.drawString(18*mm,8*mm,'GreenSpec AI  |  Indicative material screening');canvas.drawRightString(w-18*mm,8*mm,f'Page {doc.page}')
    doc=SimpleDocTemplate(buf,pagesize=A4,rightMargin=18*mm,leftMargin=18*mm,topMargin=20*mm,bottomMargin=18*mm,title=f"GreenSpec AI - {p['name']}",author='GreenSpec AI')
    doc.build(story,onFirstPage=page,onLaterPages=page)
    return buf.getvalue()
