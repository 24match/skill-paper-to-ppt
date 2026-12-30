param([string]$InputFile,[string]$Destination)
$ErrorActionPreference='Stop'
$app=New-Object -ComObject PowerPoint.Application
$doc=$null
try {
    $doc=$app.Presentations.Open($InputFile,-1,0,0)
    $height=[int](1440*$doc.PageSetup.SlideHeight/$doc.PageSetup.SlideWidth)
    $issues=@()
    foreach($slide in $doc.Slides){
        $page=$slide.SlideIndex
        $slide.Export((Join-Path $Destination ("page-{0:D3}.png" -f $page)),'PNG',1440,$height)
        foreach($shape in $slide.Shapes){
            if ($shape.HasTextFrame -and $shape.TextFrame.HasText){
                $tf=$shape.TextFrame
                $tr=$tf.TextRange
                $ratio=[Math]::Max($tr.BoundWidth/[Math]::Max(1.,$shape.Width-$tf.MarginLeft-$tf.MarginRight),$tr.BoundHeight/[Math]::Max(1.,$shape.Height-$tf.MarginTop-$tf.MarginBottom))
                if ($ratio -gt 1.025){
                    $issues+=@{page=$page;element=$shape.Name;kind='rendered-text-overflow';ratio=$ratio}
                }
            }
            if ($shape.HasTable) {
                if (($shape.Height+$shape.Top) -gt $doc.PageSetup.SlideHeight){
                    $issues+=@{page=$page;element=$shape.Name;kind='rendered-table-overflow'}
                }
                foreach($row in $shape.Table.Rows){
                    foreach($cell in $row.Cells){
                        $tf=$cell.Shape.TextFrame
                        if (($tf.TextRange.BoundHeight -gt $cell.Shape.Height+1) -or ($tf.TextRange.BoundWidth -gt $cell.Shape.Width+1)){
                            $issues+=@{page=$page;element=$shape.Name;kind='rendered-cell-overflow'}
                            break
                        }
                    }
                }
            }
        }
    }
    $engine=if($app.Path -match 'WPS|kingsoft'){'WPS'}else{'PowerPoint'}
    @{engine=$engine;issues=$issues} | ConvertTo-Json -Depth 4 | Set-Content -Encoding UTF8 -LiteralPath (Join-Path $Destination 'metrics.json')
} finally {
    if($doc){$doc.Close()}
    [void][Runtime.InteropServices.Marshal]::ReleaseComObject($app)
}
